#include <array>
#include <vector>

#include "check.h"
#include "sample_capture.h"

namespace {

std::vector<float> ramp(float start, std::size_t count) {
    std::vector<float> values(count);
    for (std::size_t index = 0; index < count; ++index) {
        values[index] = start + static_cast<float>(index);
    }
    return values;
}

}  // namespace

// 깨지면: T7 캡처가 블록 경계에서 샘플을 빠뜨리거나 겹쳐 적어 잡음 RMS가 틀린다.
TEST_CASE("SampleCapture keeps blocks back to back and stops at the requested count") {
    std::array<float, 16> storage{};
    SampleCapture capture(storage.data(), storage.size());
    CHECK(capture.arm(10));

    const std::vector<float> first = ramp(0.0f, 4);
    const std::vector<float> second = ramp(4.0f, 4);
    const std::vector<float> third = ramp(8.0f, 4);
    capture.record(first.data(), first.size());
    CHECK(!capture.complete());
    capture.record(second.data(), second.size());
    capture.record(third.data(), third.size());

    CHECK(capture.complete());
    CHECK(capture.recorded() == 10);
    for (std::size_t index = 0; index < 10; ++index) {
        CHECK(capture.samples()[index] == static_cast<float>(index));
    }
    CHECK(storage[10] == 0.0f);
}

// 깨지면: 콘솔이 캡처를 걸기 전에도 오디오 콜백이 버퍼를 덮어써, 전송 중인 샘플이 바뀐다.
TEST_CASE("SampleCapture ignores audio until armed and after it is complete") {
    std::array<float, 8> storage{};
    SampleCapture capture(storage.data(), storage.size());
    const std::vector<float> block = ramp(1.0f, 4);

    capture.record(block.data(), block.size());
    CHECK(capture.recorded() == 0);
    CHECK(!capture.complete());

    CHECK(capture.arm(4));
    capture.record(block.data(), block.size());
    const std::vector<float> later = ramp(100.0f, 4);
    capture.record(later.data(), later.size());
    CHECK(capture.recorded() == 4);
    CHECK(capture.samples()[3] == 4.0f);
}

// 깨지면: 버퍼보다 긴 캡처를 받아들여 SDRAM 버퍼 밖을 덮어쓴다.
TEST_CASE("SampleCapture refuses a count larger than its storage or zero") {
    std::array<float, 8> storage{};
    SampleCapture capture(storage.data(), storage.size());
    CHECK(!capture.arm(9));
    CHECK(!capture.arm(0));
    CHECK(capture.arm(8));
}

// 깨지면: 두 번째 capture 명령이 이전 샘플 뒤에 이어 붙여 앞 녹음이 섞인다.
TEST_CASE("SampleCapture starts over when armed again") {
    std::array<float, 8> storage{};
    SampleCapture capture(storage.data(), storage.size());
    const std::vector<float> first = ramp(1.0f, 4);
    const std::vector<float> second = ramp(50.0f, 4);

    CHECK(capture.arm(4));
    capture.record(first.data(), first.size());
    CHECK(capture.arm(4));
    CHECK(!capture.complete());
    capture.record(second.data(), second.size());
    CHECK(capture.complete());
    CHECK(capture.samples()[0] == 50.0f);
}
