#ifndef RF_HASH_TABLE_H
#define RF_HASH_TABLE_H

#include "rf/DynArray.h"

#include <cstddef>
#include <string>

namespace rf {

class HashTable {
public:
    HashTable();
    ~HashTable();

    HashTable(const HashTable&) = delete;
    HashTable& operator=(const HashTable&) = delete;

    bool insert(const std::string& name, int id);
    bool find(const std::string& name, int& id) const;
    std::size_t size() const;

private:
    struct Entry {
        std::string name;
        int id;
    };

    DynArray<Entry>* buckets_;
    std::size_t bucketCount_;
    std::size_t size_;

    static std::string cleanName(const std::string& name);
    static std::size_t hashName(const std::string& name);
    void grow();
    void insertCleanName(const std::string& name, int id);
};

}

#endif
