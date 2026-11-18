#ifndef RF_DISJOINT_SET_H
#define RF_DISJOINT_SET_H

#include "rf/DynArray.h"

#include <cstddef>
#include <stdexcept>

namespace rf {

class DisjointSet {
public:
    void addElement()
    {
        const int id = static_cast<int>(parents_.size());
        parents_.push_back(id);
        ranks_.push_back(0);
        ++componentCount_;
    }

    int find(int element)
    {
        if (element < 0 || static_cast<std::size_t>(element) >= parents_.size()) {
            throw std::out_of_range("DisjointSet element is out of range");
        }

        const std::size_t index = static_cast<std::size_t>(element);
        if (parents_[index] != element) {
            parents_[index] = find(parents_[index]);
        }
        return parents_[index];
    }

    bool unite(int first, int second)
    {
        int firstRoot = find(first);
        int secondRoot = find(second);
        if (firstRoot == secondRoot) {
            return false;
        }

        const std::size_t firstIndex = static_cast<std::size_t>(firstRoot);
        const std::size_t secondIndex = static_cast<std::size_t>(secondRoot);
        if (ranks_[firstIndex] < ranks_[secondIndex]) {
            parents_[firstIndex] = secondRoot;
        } else if (ranks_[firstIndex] > ranks_[secondIndex]) {
            parents_[secondIndex] = firstRoot;
        } else {
            parents_[secondIndex] = firstRoot;
            ++ranks_[firstIndex];
        }
        --componentCount_;
        return true;
    }

    std::size_t componentCount() const
    {
        return componentCount_;
    }

    std::size_t size() const
    {
        return parents_.size();
    }

private:
    DynArray<int> parents_;
    DynArray<int> ranks_;
    std::size_t componentCount_ = 0;
};

}

#endif
