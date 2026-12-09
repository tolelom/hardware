#include "noise_floor.h"

#include <cmath>
#include <complex>
#include <cstddef>
#include <functional>

namespace {

constexpr std::size_t kSegmentSamples = 8192;
constexpr double kBandLowHz = 125.0;
constexpr double kBandHighHz = 8000.0;
constexpr int kBandFilterOrder = 8;
constexpr double kFullScaleSineMeanSquare = 0.5;

void fourierTransform(std::vector<std::complex<double>>& values) {
    const std::size_t count = values.size();
    for (std::size_t index = 1, reversed = 0; index < count; ++index) {
        std::size_t bit = count >> 1;
        for (; reversed & bit; bit >>= 1) {
            reversed ^= bit;
        }
        reversed ^= bit;
        if (index < reversed) {
            std::swap(values[index], values[reversed]);
        }
    }
    for (std::size_t length = 2; length <= count; length <<= 1) {
        const std::complex<double> step = std::polar(1.0, -2.0 * M_PI / static_cast<double>(length));
        for (std::size_t start = 0; start < count; start += length) {
            std::complex<double> twiddle(1.0, 0.0);
            for (std::size_t offset = 0; offset < length / 2; ++offset) {
                const std::complex<double> even = values[start + offset];
                const std::complex<double> odd = values[start + offset + length / 2] * twiddle;
                values[start + offset] = even + odd;
                values[start + offset + length / 2] = even - odd;
                twiddle *= step;
            }
        }
    }
}

double butterworthBandPowerGain(double frequencyHz) {
    if (frequencyHz <= 0.0) {
        return 0.0;
    }
    const double highPass = 1.0 / (1.0 + std::pow(kBandLowHz / frequencyHz, 2 * kBandFilterOrder));
    const double lowPass = 1.0 / (1.0 + std::pow(frequencyHz / kBandHighHz, 2 * kBandFilterOrder));
    return highPass * lowPass;
}

double aWeightingPowerGain(double frequencyHz) {
    if (frequencyHz <= 0.0) {
        return 0.0;
    }
    return std::pow(10.0, aWeightingDb(frequencyHz) / 10.0);
}

double weightedMeanSquare(const std::vector<float>& samples, const std::function<double(double)>& powerGain) {
    std::vector<double> window(kSegmentSamples);
    double windowPower = 0.0;
    for (std::size_t index = 0; index < kSegmentSamples; ++index) {
        window[index] = 0.5 - 0.5 * std::cos(2.0 * M_PI * index / kSegmentSamples);
        windowPower += window[index] * window[index];
    }

    double total = 0.0;
    std::size_t segments = 0;
    std::vector<std::complex<double>> spectrum(kSegmentSamples);
    for (std::size_t start = 0; start + kSegmentSamples <= samples.size(); start += kSegmentSamples / 2) {
        for (std::size_t index = 0; index < kSegmentSamples; ++index) {
            spectrum[index] = samples[start + index] * window[index];
        }
        fourierTransform(spectrum);
        double segmentPower = 0.0;
        for (std::size_t bin = 0; bin < kSegmentSamples; ++bin) {
            const std::size_t mirrored = bin <= kSegmentSamples / 2 ? bin : kSegmentSamples - bin;
            const double frequencyHz = kNoiseFloorSampleRateHz * mirrored / kSegmentSamples;
            segmentPower += powerGain(frequencyHz) * std::norm(spectrum[bin]);
        }
        total += segmentPower / (kSegmentSamples * windowPower);
        ++segments;
    }
    return total / static_cast<double>(segments);
}

double meanSquare(const std::vector<float>& samples) {
    double sumOfSquares = 0.0;
    for (const float sample : samples) {
        sumOfSquares += static_cast<double>(sample) * sample;
    }
    return sumOfSquares / static_cast<double>(samples.size());
}

double dynamicRangeDb(double noiseMeanSquare) {
    return 10.0 * std::log10(kFullScaleSineMeanSquare / noiseMeanSquare);
}

}  // namespace

double aWeightingDb(double frequencyHz) {
    const double squared = frequencyHz * frequencyHz;
    const double response = (12194.0 * 12194.0 * squared * squared) /
                            ((squared + 20.6 * 20.6) *
                             std::sqrt((squared + 107.7 * 107.7) * (squared + 737.9 * 737.9)) *
                             (squared + 12194.0 * 12194.0));
    return 20.0 * std::log10(response) + 2.0;
}

NoiseFloor noiseFloorOf(const std::vector<float>& samples) {
    return {dynamicRangeDb(weightedMeanSquare(samples, aWeightingPowerGain)),
            dynamicRangeDb(weightedMeanSquare(samples, butterworthBandPowerGain)),
            dynamicRangeDb(meanSquare(samples))};
}
