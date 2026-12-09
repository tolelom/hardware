#pragma once

#include <cstddef>

#include "effector_processor.h"

class ConsoleHost {
public:
    virtual ~ConsoleHost() = default;
    virtual void write(const char* text) = 0;
    virtual void applyParameters(const EffectorParameters& parameters) = 0;
    virtual void setTestTone(float frequencyHz, float amplitude) = 0;
    virtual void resetToBootloader() = 0;
    virtual void startCapture(float seconds) = 0;
};

class SerialConsole {
public:
    SerialConsole(EffectorProcessor& processor, EffectorParameters& parameters, ConsoleHost& host,
                  float sampleRateHz);
    void feed(const char* bytes, std::size_t count);

private:
    void handleLine(const char* line);
    void printStatus();

    EffectorProcessor& processor_;
    EffectorParameters& parameters_;
    ConsoleHost& host_;
    float sampleRateHz_;
    char buffer_[64];
    std::size_t bufferLength_ = 0;
};
