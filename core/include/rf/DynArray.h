#ifndef RF_DYN_ARRAY_H
#define RF_DYN_ARRAY_H

#include <cstddef>
#include <stdexcept>
#include <utility>

namespace rf {

template <typename T>
class DynArray {
public:
    DynArray() : items_(nullptr), size_(0), capacity_(0) {}

    ~DynArray()
    {
        delete[] items_;
    }

    DynArray(const DynArray& other)
        : items_(other.capacity_ == 0 ? nullptr : new T[other.capacity_]),
          size_(other.size_),
          capacity_(other.capacity_)
    {
        for (std::size_t i = 0; i < size_; ++i) {
            items_[i] = other.items_[i];
        }
    }

    DynArray& operator=(const DynArray& other)
    {
        if (this != &other) {
            DynArray copy(other);
            swap(copy);
        }

        return *this;
    }

    DynArray(DynArray&& other) noexcept
        : items_(other.items_), size_(other.size_), capacity_(other.capacity_)
    {
        other.items_ = nullptr;
        other.size_ = 0;
        other.capacity_ = 0;
    }

    DynArray& operator=(DynArray&& other) noexcept
    {
        if (this != &other) {
            delete[] items_;

            items_ = other.items_;
            size_ = other.size_;
            capacity_ = other.capacity_;

            other.items_ = nullptr;
            other.size_ = 0;
            other.capacity_ = 0;
        }

        return *this;
    }

    void push_back(T value)
    {
        if (size_ == capacity_) {
            grow();
        }

        items_[size_] = std::move(value);
        ++size_;
    }

    void pop_back()
    {
        if (empty()) {
            throw std::out_of_range("cannot remove from an empty DynArray");
        }

        --size_;
    }

    T& back()
    {
        if (empty()) {
            throw std::out_of_range("cannot read the last item of an empty DynArray");
        }

        return items_[size_ - 1];
    }

    const T& back() const
    {
        if (empty()) {
            throw std::out_of_range("cannot read the last item of an empty DynArray");
        }

        return items_[size_ - 1];
    }

    void clear()
    {
        size_ = 0;
    }

    T& at(std::size_t index)
    {
        if (index >= size_) {
            throw std::out_of_range("DynArray index is out of range");
        }

        return items_[index];
    }

    const T& at(std::size_t index) const
    {
        if (index >= size_) {
            throw std::out_of_range("DynArray index is out of range");
        }

        return items_[index];
    }

    T& operator[](std::size_t index)
    {
        return items_[index];
    }

    const T& operator[](std::size_t index) const
    {
        return items_[index];
    }

    std::size_t size() const
    {
        return size_;
    }

    std::size_t capacity() const
    {
        return capacity_;
    }

    bool empty() const
    {
        return size_ == 0;
    }

private:
    T* items_;
    std::size_t size_;
    std::size_t capacity_;

    void grow()
    {
        std::size_t newCapacity = (capacity_ == 0) ? 1 : capacity_ * 2;
        T* newItems = new T[newCapacity];

        for (std::size_t i = 0; i < size_; ++i) {
            newItems[i] = std::move_if_noexcept(items_[i]);
        }

        delete[] items_;
        items_ = newItems;
        capacity_ = newCapacity;
    }

    void swap(DynArray& other) noexcept
    {
        std::swap(items_, other.items_);
        std::swap(size_, other.size_);
        std::swap(capacity_, other.capacity_);
    }
};

}

#endif
