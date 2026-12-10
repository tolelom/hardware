#include <cstring>
#include <string>
#include <vector>

#include "check.h"
#include "effector_processor.h"
#include "serial_console.h"
#include "signal_helpers.h"

namespace {

struct FakeHost : ConsoleHost {
    std::vector<std::string> writes;
    EffectorParameters applied;
    int applyCount = 0;
    float toneFrequencyHz = -1.0f;
    float toneAmplitude = -1.0f;
    int resetCount = 0;
    float captureSeconds = -1.0f;

    void write(const char* text) override { writes.emplace_back(text); }
    void applyParameters(const EffectorParameters& parameters) override {
        applied = parameters;
        ++applyCount;
    }
    void setTestTone(float frequencyHz, float amplitude) override {
        toneFrequencyHz = frequencyHz;
        toneAmplitude = amplitude;
    }
    void resetToBootloader() override { ++resetCount; }
    void startCapture(float seconds) override { captureSeconds = seconds; }
};

struct Fixture {
    EffectorProcessor processor{{kTestSampleRateHz, 48}};
    EffectorParameters parameters;
    FakeHost host;
    SerialConsole console{processor, parameters, host, kTestSampleRateHz};

    void feed(const char* text) { console.feed(text, std::strlen(text)); }
};

bool startsWith(const std::string& text, const char* prefix) {
    return text.rfind(prefix, 0) == 0;
}

}  // namespace

TEST_CASE("Console maps a knob command and applies the parameters") {
    Fixture fixture;
    fixture.feed("input 0.5\n");
    CHECK(fixture.host.applyCount == 1);
    CHECK_NEAR(fixture.host.applied.inputDriveDb, 15.0f, 1e-4f);
    CHECK(fixture.host.writes.size() == 1);
    CHECK(startsWith(fixture.host.writes[0], "gainDb="));
}

TEST_CASE("Console prints the command list for an unknown command") {
    Fixture fixture;
    fixture.feed("pga 3\n");
    CHECK(fixture.host.applyCount == 0);
    CHECK(fixture.host.writes.size() == 1);
    CHECK(startsWith(fixture.host.writes[0], "commands:"));
}

TEST_CASE("Console splits lines on CR LF and skips empty lines") {
    Fixture fixture;
    fixture.feed("\r\nstatus\r\n\n");
    CHECK(fixture.host.writes.size() == 1);
    CHECK(startsWith(fixture.host.writes[0], "gainDb="));
    CHECK(fixture.host.applyCount == 0);
}

TEST_CASE("Console handles a line that arrives in pieces") {
    Fixture fixture;
    fixture.feed("out");
    fixture.feed("put 1\n");
    CHECK(fixture.host.applyCount == 1);
    CHECK_NEAR(fixture.host.applied.outputGainDb, 12.0f, 1e-4f);
}

TEST_CASE("Console treats a command without a number as unknown") {
    Fixture fixture;
    fixture.feed("input\n");
    fixture.feed("input abc\n");
    CHECK(fixture.host.applyCount == 0);
    CHECK(fixture.host.writes.size() == 2);
    CHECK(startsWith(fixture.host.writes[0], "commands:"));
    CHECK(startsWith(fixture.host.writes[1], "commands:"));
}

TEST_CASE("Console accepts leading spaces, tabs and negative decimals") {
    Fixture fixture;
    fixture.feed("  trim\t-3\n");
    CHECK_NEAR(fixture.host.applied.unityTrimDb, -3.0f, 1e-6f);
    fixture.feed("threshold  -18.5\n");
    CHECK_NEAR(fixture.host.applied.compressor.thresholdDbfs, -18.5f, 1e-6f);
    CHECK(fixture.host.applyCount == 2);
}

TEST_CASE("Console ignores text after a number") {
    Fixture fixture;
    fixture.feed("trim -3dB\n");
    CHECK_NEAR(fixture.host.applied.unityTrimDb, -3.0f, 1e-6f);
}

TEST_CASE("Console rejects a tone without a level instead of silencing it") {
    Fixture fixture;
    fixture.feed("tone 440\n");
    fixture.feed("tone\n");
    CHECK_NEAR(fixture.host.toneFrequencyHz, -1.0f, 1e-6f);
    CHECK(fixture.host.writes.size() == 2);
    CHECK(startsWith(fixture.host.writes[0], "commands:"));
    CHECK(startsWith(fixture.host.writes[1], "commands:"));
}

TEST_CASE("Console clamps the sidechain high pass below Nyquist") {
    Fixture fixture;
    fixture.feed("sidechain 40000\n");
    CHECK(fixture.host.applied.compressor.sidechainHighPassHz < kTestSampleRateHz / 2.0f);
}

TEST_CASE("Console forwards the test tone and the bootloader reset to the host") {
    Fixture fixture;
    fixture.feed("tone 1000 -20\n");
    CHECK_NEAR(fixture.host.toneFrequencyHz, 1000.0f, 1e-3f);
    CHECK_NEAR(fixture.host.toneAmplitude, 0.1f, 1e-4f);
    fixture.feed("tone 0\n");
    CHECK_NEAR(fixture.host.toneAmplitude, 0.0f, 1e-6f);
    fixture.feed("dfu\n");
    CHECK(fixture.host.resetCount == 1);
}

// 깨지면: 명령 표의 줄이 엇갈려 blend를 바꿨는데 다른 칸이 바뀌는 식으로 노브 흉내가 엉뚱하게 먹는다.
TEST_CASE("Console sends ratio, attrel, blend and effect to their own fields") {
    Fixture fixture;
    fixture.feed("ratio 1\n");
    CHECK_NEAR(fixture.host.applied.compressor.ratio, 20.0f, 1e-3f);
    fixture.feed("attrel 1\n");
    CHECK_NEAR(fixture.host.applied.compressor.attackSeconds, 0.020f, 1e-6f);
    CHECK_NEAR(fixture.host.applied.compressor.releaseSeconds, 0.050f, 1e-6f);
    fixture.feed("blend 0.25\n");
    CHECK_NEAR(fixture.host.applied.blend, 0.25f, 1e-6f);
    fixture.feed("effect 0\n");
    CHECK(!fixture.host.applied.effectEnabled);
    CHECK(fixture.host.applyCount == 4);
}

// 깨지면: capture 명령이 host에 닿지 않거나 초가 바뀌어 T7 자체 측정 길이가 틀린다.
TEST_CASE("Console forwards capture seconds to the host and leaves the parameters alone") {
    Fixture fixture;
    fixture.feed("capture 10\n");
    CHECK_NEAR(fixture.host.captureSeconds, 10.0f, 1e-6f);
    CHECK(fixture.host.applyCount == 0);
}

// 깨지면: 0초나 음수 캡처가 host까지 가서 빈 전송이나 잘못된 버퍼 길이가 된다.
TEST_CASE("Console answers capture without a positive length with the command list") {
    Fixture fixture;
    fixture.feed("capture\n");
    fixture.feed("capture 0\n");
    fixture.feed("capture -2\n");
    CHECK(fixture.host.captureSeconds < 0.0f);
    CHECK(fixture.host.writes.size() == 3);
    CHECK(startsWith(fixture.host.writes[2], "commands:"));
}
