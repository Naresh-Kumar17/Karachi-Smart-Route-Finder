#ifndef RF_MIN_HEAP_H
#define RF_MIN_HEAP_H

#include "rf/DynArray.h"

#include <stdexcept>

namespace rf {

struct HeapItem {
    double priority;
    int placeId;
};

class MinHeap {
public:
    void push(double priority, int placeId)
    {
        HeapItem item;
        item.priority = priority;
        item.placeId = placeId;
        items_.push_back(item);

        std::size_t index = items_.size() - 1;
        while (index > 0) {
            const std::size_t parent = (index - 1) / 2;
            if (items_[parent].priority <= items_[index].priority) {
                break;
            }
            swapItems(parent, index);
            index = parent;
        }
    }

    HeapItem pop()
    {
        if (items_.empty()) {
            throw std::out_of_range("cannot remove from an empty MinHeap");
        }

        const HeapItem smallest = items_[0];
        const HeapItem last = items_.back();
        items_.pop_back();

        if (!items_.empty()) {
            items_[0] = last;
            std::size_t index = 0;
            while (true) {
                const std::size_t left = index * 2 + 1;
                const std::size_t right = left + 1;
                std::size_t smallestChild = index;

                if (left < items_.size() && items_[left].priority < items_[smallestChild].priority) {
                    smallestChild = left;
                }
                if (right < items_.size() && items_[right].priority < items_[smallestChild].priority) {
                    smallestChild = right;
                }
                if (smallestChild == index) {
                    break;
                }

                swapItems(index, smallestChild);
                index = smallestChild;
            }
        }

        return smallest;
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
    DynArray<HeapItem> items_;

    void swapItems(std::size_t first, std::size_t second)
    {
        HeapItem temporary = items_[first];
        items_[first] = items_[second];
        items_[second] = temporary;
    }
};

}

#endif
