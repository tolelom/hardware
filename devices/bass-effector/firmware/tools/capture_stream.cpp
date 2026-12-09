#include "capture_stream.h"

#include <cstdio>
#include <cstring>

namespace {

constexpr const char* kHeaderPrefix = "capture ";
constexpr const char* kRefusal = "capture too long";
constexpr const char* kFooter = "\r\ncapture end\r\n";

}  // namespace

bool captureStreamFinished(const std::string& bytes) {
    return bytes.find(kFooter) != std::string::npos || bytes.find(kRefusal) != std::string::npos;
}

std::optional<MonoAudio> parseCaptureStream(const std::string& bytes, std::string& error) {
    if (bytes.find(kRefusal) != std::string::npos) {
        error = "firmware refused: capture too long";
        return std::nullopt;
    }

    std::size_t headerStart = bytes.find(kHeaderPrefix);
    unsigned count = 0;
    unsigned rate = 0;
    while (headerStart != std::string::npos &&
           std::sscanf(bytes.c_str() + headerStart, "capture %u %u", &count, &rate) != 2) {
        headerStart = bytes.find(kHeaderPrefix, headerStart + 1);
    }
    if (headerStart == std::string::npos) {
        error = "no capture header";
        return std::nullopt;
    }
    const std::size_t lineEnd = bytes.find("\r\n", headerStart);
    if (lineEnd == std::string::npos) {
        error = "capture header has no line end";
        return std::nullopt;
    }

    const std::size_t dataStart = lineEnd + 2;
    const std::size_t dataBytes = static_cast<std::size_t>(count) * sizeof(float);
    const std::size_t footerLength = std::strlen(kFooter);
    if (bytes.size() < dataStart + dataBytes + footerLength ||
        bytes.compare(dataStart + dataBytes, footerLength, kFooter) != 0) {
        error = "capture stopped before the end line";
        return std::nullopt;
    }

    MonoAudio audio;
    audio.sampleRateHz = static_cast<int>(rate);
    audio.samples.resize(count);
    std::memcpy(audio.samples.data(), bytes.data() + dataStart, dataBytes);
    return audio;
}

const char* t7VerdictName(double aWeightedDynamicRangeDb) {
    if (aWeightedDynamicRangeDb >= kT7PassDynamicRangeDb) {
        return "pass";
    }
    if (aWeightedDynamicRangeDb >= kT7GrayDynamicRangeDb) {
        return "gray";
    }
    return "fail";
}
