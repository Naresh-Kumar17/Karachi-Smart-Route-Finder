#ifndef RF_STACK_H
#define RF_STACK_H

#include "rf/DynArray.h"

#include <stdexcept>

namespace rf {

template <typename T>
class Stack {
public:
    void push(T value)
    {
        items_.push_back(std::move(value));
    }

    T pop()
    {
        if (items_.empty()) {
            throw std::out_of_range("cannot remove from an empty Stack");
        }

        T value = std::move(items_.back());
        items_.pop_back();
        return value;
    }

    bool empty() const
    {
        return items_.empty();
    }

    std::size_t size() const
    {
        return items_.size();
    }

private:
    DynArray<T> items_;
};

}

#endif
