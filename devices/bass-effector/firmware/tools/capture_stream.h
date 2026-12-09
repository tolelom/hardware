#pragma once

#include <optional>
#include <string>

#include "wav_file.h"

constexpr double kT7PassDynamicRangeDb = 105.0;
constexpr double kT7GrayDynamicRangeDb = 98.0;

bool captureStreamFinished(const std::string& bytes);
std::optional<MonoAudio> parseCaptureStream(const std::string& bytes, std::string& error);
const char* t7VerdictName(double aWeightedDynamicRangeDb);
