#pragma once

#include <atomic>
#include <cstddef>

template <typename T, std::size_t Capacity>
class SingleProducerQueue {
public:
    bool push(T value) {
        const std::size_t write = writeIndex_.load(std::memory_order_relaxed);
        const std::size_t next = advance(write);
        if (next == readIndex_.load(std::memory_order_acquire)) {
            return false;
        }
        slots_[write] = value;
        writeIndex_.store(next, std::memory_order_release);
        return true;
    }

    bool pop(T& value) {
        const std::size_t read = readIndex_.load(std::memory_order_relaxed);
        if (read == writeIndex_.load(std::memory_order_acquire)) {
            return false;
        }
        value = slots_[read];
        readIndex_.store(advance(read), std::memory_order_release);
        return true;
    }

private:
    static constexpr std::size_t kSlots = Capacity + 1;

    static std::size_t advance(std::size_t index) { return (index + 1) % kSlots; }

    T slots_[kSlots] = {};
    std::atomic<std::size_t> writeIndex_{0};
    std::atomic<std::size_t> readIndex_{0};
};
