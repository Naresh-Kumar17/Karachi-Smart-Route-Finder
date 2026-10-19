#include "rf/DynArray.h"

#include <cassert>
#include <iostream>
#include <string>
#include <utility>

using namespace std;
using rf::DynArray;

void testPushAndGrow()
{
    DynArray<int> numbers;

    for (int i = 0; i < 1000; ++i) {
        numbers.push_back(i);
    }

    assert(numbers.size() == 1000);
    assert(numbers.capacity() >= numbers.size());
    assert(numbers[0] == 0);
    assert(numbers[999] == 999);

    DynArray<string> names;
    names.push_back("Saddar");
    names.push_back(names[0]);
    assert(names[1] == "Saddar");
}

void testPopBackAndClear()
{
    DynArray<string> names;
    names.push_back("Saddar");
    names.push_back("Clifton");

    assert(names.back() == "Clifton");
    names.pop_back();
    assert(names.back() == "Saddar");

    names.clear();
    assert(names.empty());
    assert(names.size() == 0);
}

void testBoundsChecks()
{
    DynArray<int> numbers;
    bool atThrew = false;
    bool backThrew = false;
    bool popThrew = false;

    try {
        numbers.at(0);
    } catch (const out_of_range&) {
        atThrew = true;
    }

    try {
        numbers.back();
    } catch (const out_of_range&) {
        backThrew = true;
    }

    try {
        numbers.pop_back();
    } catch (const out_of_range&) {
        popThrew = true;
    }

    assert(atThrew);
    assert(backThrew);
    assert(popThrew);
}

void testCopy()
{
    DynArray<string> original;
    original.push_back("Karachi");

    DynArray<string> copy = original;
    copy[0] = "Lahore";

    assert(original[0] == "Karachi");
    assert(copy[0] == "Lahore");

    DynArray<string> assigned;
    assigned = original;
    assigned[0] = "Hyderabad";
    assert(original[0] == "Karachi");
}

void testMove()
{
    DynArray<string> original;
    original.push_back("Karachi");

    DynArray<string> moved = std::move(original);
    assert(moved.size() == 1);
    assert(moved[0] == "Karachi");
    assert(original.empty());

    DynArray<string> assigned;
    assigned.push_back("Old value");
    assigned = std::move(moved);
    assert(assigned[0] == "Karachi");
    assert(moved.empty());
}

int main()
{
    testPushAndGrow();
    testPopBackAndClear();
    testBoundsChecks();
    testCopy();
    testMove();

    cout << "DynArray tests passed.\n";
    return 0;
}
