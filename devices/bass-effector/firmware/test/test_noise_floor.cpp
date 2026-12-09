#include <cmath>
#include <vector>

#include "check.h"
#include "noise_floor.h"
#include "render_pipeline.h"
#include "signal_helpers.h"

// 깨지면: A 가중 곡선이 IEC 61672 값에서 벗어나 T7 판정값이 레퍼런스(M87·TLC)와 다른 잣대가 된다.
TEST_CASE("A weighting follows the IEC 61672 curve at 100 Hz, 1 kHz and 10 kHz") {
    CHECK_NEAR(aWeightingDb(100.0), -19.1, 0.1);
    CHECK_NEAR(aWeightingDb(1000.0), 0.0, 0.05);
    CHECK_NEAR(aWeightingDb(10000.0), -2.5, 0.1);
}

// 깨지면: 스펙트럼 가중이 사인 하나의 전력을 잘못 모아 주파수별 판정값이 틀린다.
TEST_CASE("Noise floor weights a sine by the A curve and the 125 to 8000 Hz band") {
    const std::vector<float> low = makeSine(100.0f, 1e-4f, secondsToSamples(4.0));
    const NoiseFloor lowFloor = noiseFloorOf(low);
    CHECK_NEAR(lowFloor.unweightedDynamicRangeDb, 80.0, 0.05);
    CHECK_NEAR(lowFloor.aWeightedDynamicRangeDb, 80.0 + 19.1, 0.2);

    const std::vector<float> mid = makeSine(1000.0f, 1e-4f, secondsToSamples(4.0));
    const NoiseFloor midFloor = noiseFloorOf(mid);
    CHECK_NEAR(midFloor.aWeightedDynamicRangeDb, 80.0, 0.1);
    CHECK_NEAR(midFloor.bandDynamicRangeDb, 80.0, 0.1);

    const std::vector<float> bassLow = makeSine(31.25f, 1e-4f, secondsToSamples(4.0));
    CHECK(noiseFloorOf(bassLow).bandDynamicRangeDb > 80.0 + 60.0);

    const std::vector<float> high = makeSine(16000.0f, 1e-4f, secondsToSamples(4.0));
    CHECK(noiseFloorOf(high).bandDynamicRangeDb > 80.0 + 45.0);
}

// 깨지면: 설계서 4.4절의 "백색 잡음에서 A 가중이 대역보다 2.1dB 크다" 환산과 측정 도구가 어긋난다.
TEST_CASE("White noise reads 2.1 dB lower dynamic range A weighted than in the 125 to 8000 Hz band") {
    const std::vector<float> noise = generateModuleNoise(100.0, secondsToSamples(10.0), 7);
    const NoiseFloor floor = noiseFloorOf(noise);
    CHECK_NEAR(floor.bandDynamicRangeDb, 100.0, 0.2);
    CHECK_NEAR(floor.bandDynamicRangeDb - floor.aWeightedDynamicRangeDb, 2.1, 0.2);
    CHECK(floor.unweightedDynamicRangeDb < floor.aWeightedDynamicRangeDb);
}

// 깨지면: 다이내믹 레인지의 기준(풀스케일 사인 RMS)이 바뀌어 모든 판정이 3dB씩 밀린다.
TEST_CASE("Dynamic range is measured against a full scale sine") {
    const std::vector<float> fullScale = makeSine(1000.0f, 1.0f, secondsToSamples(2.0));
    CHECK_NEAR(noiseFloorOf(fullScale).unweightedDynamicRangeDb, 0.0, 0.05);
}
