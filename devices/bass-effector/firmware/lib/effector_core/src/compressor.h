#pragma once

#include <cstddef>

constexpr float kSidechainHighPassOffHz = 0.0f;

struct CompressorSettings {
    float thresholdDbfs = -20.0f;
    float ratio = 4.0f;
    float attackSeconds = 0.005f;
    float releaseSeconds = 0.200f;
    float sidechainHighPassHz = kSidechainHighPassOffHz;
};

class Compressor {
public:
    explicit Compressor(float sampleRateHz);

    void configure(const CompressorSettings& settings);
    void reset();
    void process(const float* input, float* output, std::size_t count);
    float currentGainDb() const { return gainDb_; }

private:
    struct HighPass {
        float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f, a1 = 0.0f, a2 = 0.0f;
        float x1 = 0.0f, x2 = 0.0f, y1 = 0.0f, y2 = 0.0f;
        float process(float input);
    };

    float sampleRateHz_;
    CompressorSettings settings_;
    float attackCoefficient_ = 0.0f;
    float releaseCoefficient_ = 0.0f;
    float levelCoefficient_ = 0.0f;
    bool sidechainFilterEnabled_ = false;
    HighPass sidechainFilter_;
    float levelPower_ = 1.0e-13f;
    float gainDb_ = 0.0f;
};
