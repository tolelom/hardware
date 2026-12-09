#pragma once

#include <algorithm>
#include <atomic>
#include <cstddef>

class SampleCapture {
public:
    SampleCapture(float* storage, std::size_t capacity) : storage_(storage), capacity_(capacity) {}

    bool arm(std::size_t count) {
        if (count == 0 || count > capacity_) {
            return false;
        }
        target_.store(0, std::memory_order_release);
        recorded_.store(0, std::memory_order_relaxed);
        target_.store(count, std::memory_order_release);
        return true;
    }

    void record(const float* block, std::size_t count) {
        const std::size_t target = target_.load(std::memory_order_acquire);
        const std::size_t recorded = recorded_.load(std::memory_order_relaxed);
        if (recorded >= target) {
            return;
        }
        const std::size_t copied = std::min(count, target - recorded);
        std::copy(block, block + copied, storage_ + recorded);
        recorded_.store(recorded + copied, std::memory_order_release);
    }

    bool complete() const {
        const std::size_t target = target_.load(std::memory_order_acquire);
        return target > 0 && recorded_.load(std::memory_order_acquire) == target;
    }

    std::size_t recorded() const { return recorded_.load(std::memory_order_acquire); }
    const float* samples() const { return storage_; }

private:
    float* storage_;
    std::size_t capacity_;
    std::atomic<std::size_t> target_{0};
    std::atomic<std::size_t> recorded_{0};
};
