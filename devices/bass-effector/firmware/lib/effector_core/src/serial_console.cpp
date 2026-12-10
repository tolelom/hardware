#include "serial_console.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "parameter_mapping.h"

namespace {

constexpr float kMaximumInputDriveDb = 30.0f;
constexpr float kMaximumSidechainHighPassFraction = 0.45f;
constexpr std::size_t kMaximumNumbers = 2;
constexpr const char* kCommandList =
    "commands: input|ratio|attrel|blend|output <0..1>, threshold <dBFS>, "
    "sidechain <Hz>, trim <dB>, effect <0|1>, tone <Hz> <dBFS>, tone 0, capture <s>, status, dfu\r\n";

struct CommandLine {
    char name[16] = {0};
    float numbers[kMaximumNumbers] = {0.0f, 0.0f};
    std::size_t numberCount = 0;
};

struct ParameterCommand {
    const char* name;
    void (*apply)(EffectorParameters& parameters, float value, float sampleRateHz);
};

constexpr ParameterCommand kParameterCommands[] = {
    {"input",
     [](EffectorParameters& parameters, float value, float) {
         parameters.inputDriveDb = parameter_mapping::inputDriveDbFromKnob(value, kMaximumInputDriveDb);
     }},
    {"ratio",
     [](EffectorParameters& parameters, float value, float) {
         parameters.compressor.ratio = parameter_mapping::ratioFromKnob(value);
     }},
    {"attrel",
     [](EffectorParameters& parameters, float value, float) {
         const parameter_mapping::AttackRelease times = parameter_mapping::attackReleaseFromKnob(value);
         parameters.compressor.attackSeconds = times.attackSeconds;
         parameters.compressor.releaseSeconds = times.releaseSeconds;
     }},
    {"blend",
     [](EffectorParameters& parameters, float value, float) {
         parameters.blend = parameter_mapping::clampKnob(value);
     }},
    {"output",
     [](EffectorParameters& parameters, float value, float) {
         parameters.outputGainDb = parameter_mapping::outputGainDbFromKnob(value);
     }},
    {"threshold",
     [](EffectorParameters& parameters, float value, float) {
         parameters.compressor.thresholdDbfs = value;
     }},
    {"sidechain",
     [](EffectorParameters& parameters, float value, float sampleRateHz) {
         const float maximumSidechainHighPassHz = kMaximumSidechainHighPassFraction * sampleRateHz;
         parameters.compressor.sidechainHighPassHz =
             std::clamp(value, kSidechainHighPassOffHz, maximumSidechainHighPassHz);
     }},
    {"trim",
     [](EffectorParameters& parameters, float value, float) {
         parameters.unityTrimDb = value;
     }},
    {"effect",
     [](EffectorParameters& parameters, float value, float) {
         parameters.effectEnabled = value > 0.5f;
     }},
};

bool isSpace(char character) {
    return character == ' ' || character == '\t';
}

const char* skipSpaces(const char* text) {
    while (isSpace(*text)) {
        ++text;
    }
    return text;
}

CommandLine commandLineOf(const char* line) {
    CommandLine commandLine;
    const char* cursor = skipSpaces(line);
    std::size_t nameLength = 0;
    while (cursor[nameLength] != '\0' && !isSpace(cursor[nameLength]) &&
           nameLength < sizeof(commandLine.name) - 1) {
        commandLine.name[nameLength] = cursor[nameLength];
        ++nameLength;
    }
    cursor += nameLength;

    while (commandLine.numberCount < kMaximumNumbers) {
        char* end = nullptr;
        const float value = std::strtof(cursor, &end);
        if (end == cursor) {
            break;
        }
        commandLine.numbers[commandLine.numberCount++] = value;
        cursor = end;
    }
    return commandLine;
}

const ParameterCommand* findParameterCommand(const char* name) {
    for (const ParameterCommand& command : kParameterCommands) {
        if (std::strcmp(command.name, name) == 0) {
            return &command;
        }
    }
    return nullptr;
}

}  // namespace

SerialConsole::SerialConsole(EffectorProcessor& processor, EffectorParameters& parameters,
                             ConsoleHost& host, float sampleRateHz)
    : processor_(processor), parameters_(parameters), host_(host), sampleRateHz_(sampleRateHz) {}

void SerialConsole::feed(const char* bytes, std::size_t count) {
    for (std::size_t index = 0; index < count; ++index) {
        const char character = bytes[index];
        if (character == '\n' || character == '\r') {
            if (bufferLength_ > 0) {
                buffer_[bufferLength_] = '\0';
                handleLine(buffer_);
                bufferLength_ = 0;
            }
        } else if (bufferLength_ < sizeof(buffer_) - 1) {
            buffer_[bufferLength_++] = character;
        }
    }
}

void SerialConsole::handleLine(const char* line) {
    const CommandLine commandLine = commandLineOf(line);
    if (commandLine.name[0] == '\0') {
        return;
    }

    const ParameterCommand* parameterCommand = findParameterCommand(commandLine.name);
    if (parameterCommand != nullptr && commandLine.numberCount >= 1) {
        parameterCommand->apply(parameters_, commandLine.numbers[0], sampleRateHz_);
        host_.applyParameters(parameters_);
        printStatus();
        return;
    }
    const bool toneOff = commandLine.numberCount == 1 && commandLine.numbers[0] == 0.0f;
    if (std::strcmp(commandLine.name, "tone") == 0 && (toneOff || commandLine.numberCount == 2)) {
        const float amplitude = toneOff ? 0.0f : parameter_mapping::decibelsToGain(commandLine.numbers[1]);
        host_.setTestTone(commandLine.numbers[0], amplitude);
        host_.applyParameters(parameters_);
        printStatus();
        return;
    }
    if (std::strcmp(commandLine.name, "capture") == 0 && commandLine.numberCount >= 1 &&
        commandLine.numbers[0] > 0.0f) {
        host_.startCapture(commandLine.numbers[0]);
        return;
    }
    if (std::strcmp(commandLine.name, "dfu") == 0) {
        host_.write("entering DFU bootloader\r\n");
        host_.resetToBootloader();
        return;
    }
    if (std::strcmp(commandLine.name, "status") == 0) {
        printStatus();
        return;
    }
    host_.write(kCommandList);
}

void SerialConsole::printStatus() {
    char message[160];
    std::snprintf(message, sizeof message,
                  "gainDb=%.2f peakDbfs=%.2f meter=0x%02X drive=%.1f ratio=%.2f\r\n",
                  processor_.currentGainDb(), processor_.lastBlockPeakDbfs(),
                  static_cast<unsigned>(processor_.meterBits()), parameters_.inputDriveDb,
                  parameters_.compressor.ratio);
    host_.write(message);
}
