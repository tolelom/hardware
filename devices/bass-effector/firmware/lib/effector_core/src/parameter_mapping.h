#pragma once

namespace parameter_mapping {

struct AttackRelease {
    float attackSeconds;
    float releaseSeconds;
};

constexpr float kMinimumRatio = 1.0f;
constexpr float kMaximumRatio = 20.0f;
constexpr float kFastestAttackSeconds = 0.0005f;
constexpr float kSlowestAttackSeconds = 0.020f;
constexpr float kSlowestReleaseSeconds = 1.0f;
constexpr float kFastestReleaseSeconds = 0.050f;
constexpr float kMinimumOutputDb = -30.0f;
constexpr float kMaximumOutputDb = 12.0f;

float clampKnob(float knob);
float ratioFromKnob(float knob);
AttackRelease attackReleaseFromKnob(float knob);
float outputGainDbFromKnob(float knob);
float inputDriveDbFromKnob(float knob, float maximumDriveDb);
float decibelsToGain(float decibels);

}  // namespace parameter_mapping
