#include <algorithm>
#include <cstdio>
#include <cstring>

#include "daisy_seed.h"
#include "effector_processor.h"
#include "sample_capture.h"
#include "serial_console.h"
#include "single_producer_queue.h"

using daisy::AudioHandle;
using daisy::DaisySeed;
using daisy::SaiHandle;
using daisy::System;
using daisy::UsbHandle;

namespace {

using SampleRate = SaiHandle::Config::SampleRate;

constexpr std::size_t hertzOf(SampleRate rate) {
    switch (rate) {
        case SampleRate::SAI_8KHZ: return 8000;
        case SampleRate::SAI_16KHZ: return 16000;
        case SampleRate::SAI_32KHZ: return 32000;
        case SampleRate::SAI_48KHZ: return 48000;
        case SampleRate::SAI_96KHZ: return 96000;
        case SampleRate::SAI_192KHZ: return 192000;
    }
    return 0;
}

constexpr SampleRate kSampleRate = SampleRate::SAI_48KHZ;
constexpr int kBlockSamples = 48;
constexpr std::size_t kReceiveQueueCharacters = 256;
constexpr uint32_t kUsbEnumerationWaitMs = 500;
constexpr uint32_t kReplyFlushWaitMs = 50;
constexpr uint32_t kConsolePollIntervalMs = 1;
constexpr std::size_t kCaptureCapacitySeconds = 10;
constexpr std::size_t kCaptureCapacitySamples = hertzOf(kSampleRate) * kCaptureCapacitySeconds;
constexpr std::size_t kTransmitChunkBytes = 4096;
constexpr uint32_t kTransmitRetryLimit = 2000;

DaisySeed hardware;
SingleProducerQueue<char, kReceiveQueueCharacters> receivedCharacters;
EffectorProcessor* audioProcessor = nullptr;
DSY_SDRAM_BSS float captureStorage[kCaptureCapacitySamples];
SampleCapture capture(captureStorage, kCaptureCapacitySamples);

class InterruptsDisabled {
public:
    InterruptsDisabled() { __disable_irq(); }
    ~InterruptsDisabled() { __enable_irq(); }
    InterruptsDisabled(const InterruptsDisabled&) = delete;
    InterruptsDisabled& operator=(const InterruptsDisabled&) = delete;
};

class UsbSerialPort {
public:
    bool send(const char* text) { return send(text, std::strlen(text)); }

    bool send(const void* bytes, std::size_t count) {
        const auto* source = static_cast<const uint8_t*>(bytes);
        for (std::size_t sent = 0; sent < count;) {
            const std::size_t chunk = std::min(kTransmitChunkBytes, count - sent);
            if (!transmitCopy(source + sent, chunk)) {
                return false;
            }
            sent += chunk;
        }
        return true;
    }

private:
    bool transmitCopy(const uint8_t* bytes, std::size_t count) {
        uint8_t* idleBuffer = stagingBuffers_[nextBuffer_];
        std::memcpy(idleBuffer, bytes, count);
        for (uint32_t retries = 0; retries <= kTransmitRetryLimit; ++retries) {
            if (hardware.usb_handle.TransmitInternal(idleBuffer, count) == UsbHandle::Result::OK) {
                nextBuffer_ = 1 - nextBuffer_;
                return true;
            }
            System::Delay(1);
        }
        return false;
    }

    uint8_t stagingBuffers_[2][kTransmitChunkBytes];
    int nextBuffer_ = 0;
};

class CaptureUploader {
public:
    CaptureUploader(UsbSerialPort& port, float sampleRateHz) : port_(port), sampleRateHz_(sampleRateHz) {}

    bool start(float seconds) {
        const auto count = static_cast<std::size_t>(seconds * sampleRateHz_);
        if (!capture.arm(count)) {
            return false;
        }
        pending_ = true;
        return true;
    }

    void sendWhenComplete() {
        if (!pending_ || !capture.complete()) {
            return;
        }
        pending_ = false;

        char header[48];
        std::snprintf(header, sizeof header, "capture %u %u\r\n", static_cast<unsigned>(capture.recorded()),
                      static_cast<unsigned>(sampleRateHz_));

        port_.send(header) && port_.send(capture.samples(), capture.recorded() * sizeof(float)) &&
            port_.send("\r\ncapture end\r\n");
    }

private:
    UsbSerialPort& port_;
    float sampleRateHz_;
    bool pending_ = false;
};

class DaisyConsoleHost : public ConsoleHost {
public:
    DaisyConsoleHost(EffectorProcessor& processor, UsbSerialPort& port, CaptureUploader& uploader)
        : processor_(processor), port_(port), uploader_(uploader) {}

    void write(const char* text) override { port_.send(text); }

    void applyParameters(const EffectorParameters& next) override {
        InterruptsDisabled audioPaused;
        processor_.setParameters(next);
    }

    void setTestTone(float frequencyHz, float amplitude) override {
        InterruptsDisabled audioPaused;
        processor_.setTestTone(frequencyHz, amplitude);
    }

    void resetToBootloader() override {
        System::Delay(kReplyFlushWaitMs);
        System::ResetToBootloader();
    }

    void startCapture(float seconds) override {
        if (!uploader_.start(seconds)) {
            write("capture too long\r\n");
        }
    }

private:
    EffectorProcessor& processor_;
    UsbSerialPort& port_;
    CaptureUploader& uploader_;
};

void onUsbReceive(uint8_t* buffer, uint32_t* length) {
    for (uint32_t index = 0; index < *length; ++index) {
        if (!receivedCharacters.push(static_cast<char>(buffer[index]))) {
            return;
        }
    }
}

void audioCallback(AudioHandle::InputBuffer input, AudioHandle::OutputBuffer output, size_t size) {
    capture.record(input[0], size);
    audioProcessor->process(input[0], output[0], size);
    std::copy(output[0], output[0] + size, output[1]);
}

void configureBoard() {
    hardware.Init();
    hardware.SetAudioBlockSize(kBlockSamples);
    hardware.SetAudioSampleRate(kSampleRate);
    hardware.usb_handle.Init(UsbHandle::FS_INTERNAL);
    hardware.usb_handle.SetReceiveCallback(onUsbReceive, UsbHandle::FS_INTERNAL);
}

void startAudio(EffectorProcessor& processor, const EffectorParameters& parameters) {
    processor.setParameters(parameters);
    audioProcessor = &processor;
    hardware.StartAudio(audioCallback);
}

void announceReady(ConsoleHost& host) {
    System::Delay(kUsbEnumerationWaitMs);
    host.write("effector stage 1 ready. type status\r\n");
}

[[noreturn]] void runConsole(SerialConsole& console, CaptureUploader& uploader) {
    while (true) {
        char character = 0;
        while (receivedCharacters.pop(character)) {
            console.feed(&character, 1);
        }
        uploader.sendWhenComplete();
        System::Delay(kConsolePollIntervalMs);
    }
}

}  // namespace

int main() {
    configureBoard();

    const float sampleRateHz = hardware.AudioSampleRate();
    EffectorProcessor processor({sampleRateHz, kBlockSamples});
    EffectorParameters parameters;
    UsbSerialPort port;
    CaptureUploader uploader(port, sampleRateHz);
    DaisyConsoleHost host(processor, port, uploader);
    SerialConsole console(processor, parameters, host, sampleRateHz);

    startAudio(processor, parameters);
    announceReady(host);
    runConsole(console, uploader);
}
