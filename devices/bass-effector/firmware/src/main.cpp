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

constexpr SaiHandle::Config::SampleRate kSampleRate = SaiHandle::Config::SampleRate::SAI_48KHZ;
constexpr int kBlockSamples = 48;
constexpr std::size_t kReceiveQueueCharacters = 256;
constexpr uint32_t kUsbEnumerationWaitMs = 500;
constexpr uint32_t kReplyFlushWaitMs = 50;
constexpr uint32_t kConsolePollIntervalMs = 1;
constexpr std::size_t kCaptureCapacitySamples = 48000 * 10;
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

bool transmitAll(const uint8_t* bytes, std::size_t count) {
    std::size_t sent = 0;
    uint32_t retries = 0;
    while (sent < count) {
        const std::size_t chunk = std::min(kTransmitChunkBytes, count - sent);
        if (hardware.usb_handle.TransmitInternal(const_cast<uint8_t*>(bytes + sent), chunk) ==
            UsbHandle::Result::OK) {
            sent += chunk;
            retries = 0;
        } else if (++retries > kTransmitRetryLimit) {
            return false;
        } else {
            System::Delay(1);
        }
    }
    return true;
}

class DaisyConsoleHost : public ConsoleHost {
public:
    DaisyConsoleHost(EffectorProcessor& processor, float sampleRateHz)
        : processor_(processor), sampleRateHz_(sampleRateHz) {}

    void write(const char* text) override {
        hardware.usb_handle.TransmitInternal(reinterpret_cast<uint8_t*>(const_cast<char*>(text)),
                                             std::strlen(text));
    }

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
        const auto count = static_cast<std::size_t>(seconds * sampleRateHz_);
        if (!capture.arm(count)) {
            write("capture too long\r\n");
            return;
        }
        transmitPending_ = true;
    }

    void transmitCaptureWhenComplete() {
        if (!transmitPending_ || !capture.complete()) {
            return;
        }
        transmitPending_ = false;
        static char header[48];
        const int headerLength = std::snprintf(header, sizeof header, "capture %u %u\r\n",
                                               static_cast<unsigned>(capture.recorded()),
                                               static_cast<unsigned>(sampleRateHz_));
        static const char footer[] = "\r\ncapture end\r\n";
        transmitAll(reinterpret_cast<const uint8_t*>(header), static_cast<std::size_t>(headerLength));
        transmitAll(reinterpret_cast<const uint8_t*>(capture.samples()), capture.recorded() * sizeof(float));
        transmitAll(reinterpret_cast<const uint8_t*>(footer), sizeof footer - 1);
    }

private:
    EffectorProcessor& processor_;
    float sampleRateHz_;
    bool transmitPending_ = false;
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

[[noreturn]] void runConsole(SerialConsole& console, DaisyConsoleHost& host) {
    while (true) {
        char character = 0;
        while (receivedCharacters.pop(character)) {
            console.feed(&character, 1);
        }
        host.transmitCaptureWhenComplete();
        System::Delay(kConsolePollIntervalMs);
    }
}

}  // namespace

int main() {
    configureBoard();

    const float sampleRateHz = hardware.AudioSampleRate();
    EffectorProcessor processor({sampleRateHz, kBlockSamples});
    EffectorParameters parameters;
    DaisyConsoleHost host(processor, sampleRateHz);
    SerialConsole console(processor, parameters, host, sampleRateHz);

    startAudio(processor, parameters);
    announceReady(host);
    runConsole(console, host);
}
