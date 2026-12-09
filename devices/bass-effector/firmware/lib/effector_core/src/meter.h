#pragma once

#include <array>
#include <cstdint>

using MeterLeds = std::uint8_t;

class Meter {
public:
    struct Config {
        std::array<float, 8> thresholdsDb;
        float clipLevelDbfs;
        int clipHoldBlocks;
        int blinkHalfPeriodBlocks;
    };

    explicit Meter(const Config& config);

    MeterLeds processBlock(float gainReductionDb, float blockPeakDbfs);

private:
    Config config_;
    int clipBlocksRemaining_ = 0;
    int clipElapsedBlocks_ = 0;
};
