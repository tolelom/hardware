#include <fcntl.h>
#include <poll.h>
#include <termios.h>
#include <unistd.h>

#include <chrono>
#include <thread>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>

#include "capture_stream.h"
#include "noise_floor.h"
#include "wav_file.h"

namespace {

constexpr const char* kDefaultDevice = "/dev/ttyACM0";
constexpr double kDefaultSeconds = 10.0;
constexpr double kTransferAllowanceSeconds = 60.0;
constexpr auto kLineClearSettle = std::chrono::milliseconds(300);

int printUsage() {
    std::fprintf(stderr, "usage: capture_noise output.wav [--seconds s] [--device path]\n");
    return 2;
}

int openRawSerial(const char* device) {
    const int descriptor = open(device, O_RDWR | O_NOCTTY);
    if (descriptor < 0) {
        return -1;
    }
    termios settings{};
    tcgetattr(descriptor, &settings);
    cfmakeraw(&settings);
    tcsetattr(descriptor, TCSANOW, &settings);
    tcflush(descriptor, TCIOFLUSH);
    return descriptor;
}

bool clearBoardLine(int descriptor) {
    if (write(descriptor, "\r\n", 2) != 2) {
        return false;
    }
    std::this_thread::sleep_for(kLineClearSettle);
    tcflush(descriptor, TCIFLUSH);
    return true;
}

std::string receiveUntilFinished(int descriptor, double timeoutSeconds) {
    std::string bytes;
    char buffer[8192];
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::duration<double>(timeoutSeconds);
    while (!captureStreamFinished(bytes) && std::chrono::steady_clock::now() < deadline) {
        pollfd waiting{descriptor, POLLIN, 0};
        if (poll(&waiting, 1, 200) <= 0) {
            continue;
        }
        const ssize_t received = read(descriptor, buffer, sizeof buffer);
        if (received > 0) {
            bytes.append(buffer, static_cast<std::size_t>(received));
        }
    }
    return bytes;
}

bool writeFile(const char* path, const std::vector<std::uint8_t>& bytes) {
    std::ofstream file(path, std::ios::binary);
    file.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    return static_cast<bool>(file);
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        return printUsage();
    }
    const char* outputPath = argv[1];
    const char* device = kDefaultDevice;
    double seconds = kDefaultSeconds;
    for (int index = 2; index < argc; ++index) {
        const std::string option = argv[index];
        if (option == "--seconds" && index + 1 < argc) {
            seconds = std::atof(argv[++index]);
        } else if (option == "--device" && index + 1 < argc) {
            device = argv[++index];
        } else {
            return printUsage();
        }
    }

    const int descriptor = openRawSerial(device);
    if (descriptor < 0) {
        std::fprintf(stderr, "cannot open %s\n", device);
        return 1;
    }
    const std::string command = "capture " + std::to_string(seconds) + "\r\n";
    if (!clearBoardLine(descriptor) ||
        write(descriptor, command.data(), command.size()) != static_cast<ssize_t>(command.size())) {
        std::fprintf(stderr, "cannot send the capture command\n");
        close(descriptor);
        return 1;
    }
    const std::string bytes = receiveUntilFinished(descriptor, seconds + kTransferAllowanceSeconds);
    close(descriptor);

    std::string error;
    const std::optional<MonoAudio> audio = parseCaptureStream(bytes, error);
    if (!audio) {
        std::fprintf(stderr, "%s (received %zu bytes)\n", error.c_str(), bytes.size());
        return 1;
    }
    if (!writeFile(outputPath, encodeFloatWav(*audio))) {
        std::fprintf(stderr, "cannot write %s\n", outputPath);
        return 1;
    }

    const NoiseFloor floor = noiseFloorOf(audio->samples);
    std::printf("samples %zu at %d Hz -> %s\n", audio->samples.size(), audio->sampleRateHz, outputPath);
    std::printf("dynamic range A-weighted %.1f dB, 125-8000 Hz %.1f dB, unweighted %.1f dB\n",
                floor.aWeightedDynamicRangeDb, floor.bandDynamicRangeDb, floor.unweightedDynamicRangeDb);
    std::printf("T7 %s\n", t7VerdictName(floor.aWeightedDynamicRangeDb));
    return 0;
}
