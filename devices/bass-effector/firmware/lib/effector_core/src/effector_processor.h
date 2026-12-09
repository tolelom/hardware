#pragma once

#include <cstddef>
#include <cstdint>

#include "compressor.h"
#include "dc_blocker.h"
#include "meter.h"

struct EffectorParameters {
    float inputDriveDb = 0.0f;
    CompressorSettings compressor;
    float blend = 1.0f;
    float outputGainDb = 0.0f;
    float unityTrimDb = 0.0f;
    bool effectEnabled = true;
};

class EffectorProcessor {
public:
    struct Settings {
        float sampleRateHz;
        int blockSamples;
    };

    static constexpr int kMaximumBlockSamples = 128;

    explicit EffectorProcessor(const Settings& settings);

    void setParameters(const EffectorParameters& parameters) { parameters_ = parameters; }
    void setTestTone(float frequencyHz, float amplitude);
    void process(const float* input, float* output, std::size_t count);

    float currentGainDb() const { return compressor_.currentGainDb(); }
    float lastBlockPeakDbfs() const { return lastBlockPeakDbfs_; }
    MeterLeds meterBits() const { return meterBits_; }

private:
    float sampleRateHz_;
    float blockSeconds_;
    EffectorParameters parameters_;
    DcBlocker dcBlocker_;
    Compressor compressor_;
    Meter meter_;
    float effectMix_ = 1.0f;
    float dry_[kMaximumBlockSamples];
    float wet_[kMaximumBlockSamples];
    float testToneFrequencyHz_ = 0.0f;
    float testToneAmplitude_ = 0.0f;
    double testTonePhase_ = 0.0;
    float lastBlockPeakDbfs_ = -120.0f;
    MeterLeds meterBits_ = 0;
};
