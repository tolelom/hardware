#include <cstring>
#include <string>
#include <vector>

#include "capture_stream.h"
#include "check.h"

namespace {

std::string streamOf(const std::string& before, const std::vector<float>& samples, unsigned rate) {
    std::string bytes = before + "capture " + std::to_string(samples.size()) + " " + std::to_string(rate) + "\r\n";
    bytes.append(reinterpret_cast<const char*>(samples.data()), samples.size() * sizeof(float));
    bytes += "\r\ncapture end\r\n";
    return bytes;
}

}  // namespace

// 깨지면: PC 도구가 펌웨어 전송 형식과 어긋나 캡처 샘플을 엉뚱한 바이트에서 읽는다.
TEST_CASE("Capture stream yields the samples and rate after earlier console lines") {
    const std::vector<float> samples = {0.5f, -0.25f, 1e-6f, 0.0f};
    const std::string bytes = streamOf("gainDb=0.00 peakDbfs=-92.6\r\n", samples, 48000);
    std::string error;
    const std::optional<MonoAudio> audio = parseCaptureStream(bytes, error);
    CHECK(audio.has_value());
    CHECK(audio->sampleRateHz == 48000);
    CHECK(audio->samples == samples);
}

// 깨지면: 전송이 중간에 끊긴 캡처를 온전한 것처럼 분석해 짧은 녹음으로 판정한다.
TEST_CASE("Capture stream refuses a transfer that stops before the end line") {
    const std::vector<float> samples = {0.5f, -0.25f, 0.125f, 0.0f};
    std::string bytes = streamOf("", samples, 48000);
    bytes.resize(bytes.size() - std::strlen("\r\ncapture end\r\n") - sizeof(float));
    std::string error;
    CHECK(!parseCaptureStream(bytes, error).has_value());
    CHECK(!error.empty());
}

// 깨지면: 펌웨어의 거절 응답을 놓쳐 도구가 오지 않을 샘플을 기다리거나 빈 결과를 판정한다.
TEST_CASE("Capture stream reports the firmware refusal") {
    std::string error;
    CHECK(!parseCaptureStream("capture too long\r\n", error).has_value());
    CHECK(error.find("too long") != std::string::npos);
}

// 깨지면: T7 판정 구간(105dB 통과, 98~105dB 회색, 98dB 미만 미달)이 설계서와 달라진다.
TEST_CASE("T7 verdict follows the design thresholds") {
    CHECK(std::string(t7VerdictName(105.0)) == "pass");
    CHECK(std::string(t7VerdictName(104.9)) == "gray");
    CHECK(std::string(t7VerdictName(98.0)) == "gray");
    CHECK(std::string(t7VerdictName(97.9)) == "fail");
}
