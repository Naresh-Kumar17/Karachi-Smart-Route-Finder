#include "rf/HashTable.h"

#include <cctype>

namespace rf {

HashTable::HashTable()
    : buckets_(new DynArray<Entry>[17]), bucketCount_(17), size_(0)
{
}

HashTable::~HashTable()
{
    delete[] buckets_;
}

bool HashTable::insert(const std::string& name, int id)
{
    const std::string clean = cleanName(name);
    if (clean.empty()) {
        return false;
    }

    int existingId = 0;
    if (find(clean, existingId)) {
        return false;
    }

    if ((size_ + 1) * 4 > bucketCount_ * 3) {
        grow();
    }

    insertCleanName(clean, id);
    ++size_;
    return true;
}

bool HashTable::find(const std::string& name, int& id) const
{
    const std::string clean = cleanName(name);
    if (clean.empty()) {
        return false;
    }

    const DynArray<Entry>& bucket = buckets_[hashName(clean) % bucketCount_];
    for (std::size_t i = 0; i < bucket.size(); ++i) {
        if (bucket[i].name == clean) {
            id = bucket[i].id;
            return true;
        }
    }
    return false;
}

std::size_t HashTable::size() const
{
    return size_;
}

std::string HashTable::cleanName(const std::string& name)
{
    std::size_t first = 0;
    while (first < name.size() && std::isspace(static_cast<unsigned char>(name[first]))) {
        ++first;
    }

    std::size_t last = name.size();
    while (last > first && std::isspace(static_cast<unsigned char>(name[last - 1]))) {
        --last;
    }

    std::string result = name.substr(first, last - first);
    for (char& character : result) {
        character = static_cast<char>(std::tolower(static_cast<unsigned char>(character)));
    }
    return result;
}

std::size_t HashTable::hashName(const std::string& name)
{
    std::size_t hash = 2166136261u;
    for (unsigned char character : name) {
        hash ^= character;
        hash *= 16777619u;
    }
    return hash;
}

void HashTable::grow()
{
    const std::size_t newBucketCount = bucketCount_ * 2 + 1;
    DynArray<Entry>* newBuckets = new DynArray<Entry>[newBucketCount];

    for (std::size_t i = 0; i < bucketCount_; ++i) {
        for (std::size_t j = 0; j < buckets_[i].size(); ++j) {
            const Entry& entry = buckets_[i][j];
            DynArray<Entry>& bucket = newBuckets[hashName(entry.name) % newBucketCount];
            bucket.push_back(entry);
        }
    }

    delete[] buckets_;
    buckets_ = newBuckets;
    bucketCount_ = newBucketCount;
}

void HashTable::insertCleanName(const std::string& name, int id)
{
    Entry entry;
    entry.name = name;
    entry.id = id;
    buckets_[hashName(name) % bucketCount_].push_back(std::move(entry));
}

}
