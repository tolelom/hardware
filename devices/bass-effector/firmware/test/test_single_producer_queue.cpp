#include <string>

#include "check.h"
#include "single_producer_queue.h"

// 깨지면: 시리얼 콘솔 명령이 버퍼를 한 바퀴 돈 뒤부터 순서가 섞이거나 글자가 빠진다.
TEST_CASE("SingleProducerQueue keeps characters in order across the wrap-around") {
    SingleProducerQueue<char, 4> queue;
    std::string received;
    for (const char character : std::string("status\r\nratio 0.5\r\n")) {
        CHECK(queue.push(character));
        char popped = 0;
        CHECK(queue.pop(popped));
        received += popped;
    }
    CHECK(received == "status\r\nratio 0.5\r\n");
}

// 깨지면: 메인 루프가 늦어 큐가 차는 순간 이미 받은 명령이 덮어써져 엉뚱한 명령이 실행된다.
TEST_CASE("SingleProducerQueue refuses a character when full and keeps the earlier ones") {
    SingleProducerQueue<char, 4> queue;
    for (const char character : std::string("abcd")) {
        CHECK(queue.push(character));
    }
    CHECK(!queue.push('e'));

    std::string received;
    char popped = 0;
    while (queue.pop(popped)) {
        received += popped;
    }
    CHECK(received == "abcd");
}
