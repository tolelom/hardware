#pragma once

#include <vector>

constexpr double kNoiseFloorSampleRateHz = 48000.0;

struct NoiseFloor {
    double aWeightedDynamicRangeDb;
    double bandDynamicRangeDb;
    double unweightedDynamicRangeDb;
};

double aWeightingDb(double frequencyHz);
NoiseFloor noiseFloorOf(const std::vector<float>& samples);
