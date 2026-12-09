#include <algorithm>
#include <cstring>

#include "daisy_seed.h"
#include "effector_processor.h"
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

DaisySeed hardware;
SingleProducerQueue<char, kReceiveQueueCharacters> receivedCharacters;
EffectorProcessor* audioProcessor = nullptr;

class InterruptsDisabled {
public:
    InterruptsDisabled() { __disable_irq(); }
    ~InterruptsDisabled() { __enable_irq(); }
    InterruptsDisabled(const InterruptsDisabled&) = delete;
    InterruptsDisabled& operator=(const InterruptsDisabled&) = delete;
};

class DaisyConsoleHost : public ConsoleHost {
public:
    explicit DaisyConsoleHost(EffectorProcessor& processor) : processor_(processor) {}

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

private:
    EffectorProcessor& processor_;
};

void onUsbReceive(uint8_t* buffer, uint32_t* length) {
    for (uint32_t index = 0; index < *length; ++index) {
        if (!receivedCharacters.push(static_cast<char>(buffer[index]))) {
            return;
        }
    }
}

void audioCallback(AudioHandle::InputBuffer input, AudioHandle::OutputBuffer output, size_t size) {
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

[[noreturn]] void runConsole(SerialConsole& console) {
    while (true) {
        char character = 0;
        while (receivedCharacters.pop(character)) {
            console.feed(&character, 1);
        }
        System::Delay(kConsolePollIntervalMs);
    }
}

}  // namespace

int main() {
    configureBoard();

    const float sampleRateHz = hardware.AudioSampleRate();
    EffectorProcessor processor({sampleRateHz, kBlockSamples});
    EffectorParameters parameters;
    DaisyConsoleHost host(processor);
    SerialConsole console(processor, parameters, host, sampleRateHz);

    startAudio(processor, parameters);
    announceReady(host);
    runConsole(console);
}
