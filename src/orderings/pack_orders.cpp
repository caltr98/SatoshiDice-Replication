// Convert saved 32-bit order records to portable Parquet without changing a row.
// The scanner stores the row number in bits 0..23 and three two-bit labels.
#include "duckdb.h"
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
namespace fs = std::filesystem;
using std::string;

struct Database {
    duckdb_database database = nullptr;
    duckdb_connection connection = nullptr;

    Database() {
        if (duckdb_open(nullptr, &database) || duckdb_connect(database, &connection))
            throw std::runtime_error("Could not start DuckDB");
    }
    ~Database() {
        duckdb_disconnect(&connection);
        duckdb_close(&database);
    }

    void execute(const string &sql) {
        duckdb_result result{};
        if (duckdb_query(connection, sql.c_str(), &result)) {
            string message = duckdb_result_error(&result);
            duckdb_destroy_result(&result);
            throw std::runtime_error(message);
        }
        duckdb_destroy_result(&result);
    }
};

std::vector<int32_t> read_words(const fs::path &path) {
    std::ifstream input(path, std::ios::binary | std::ios::ate);
    if (!input || input.tellg() <= 0 || input.tellg() % 4)
        throw std::runtime_error("Invalid input " + path.string());
    std::vector<int32_t> words(input.tellg() / 4);
    input.seekg(0);
    if (!input.read(reinterpret_cast<char *>(words.data()), words.size() * 4))
        throw std::runtime_error("Incomplete order " + path.string());
    return words;
}

void append(Database &db, const std::vector<int32_t> &words) {
    duckdb_appender writer = nullptr;
    if (duckdb_appender_create(db.connection, nullptr, "original", &writer))
        throw std::runtime_error("Could not open input table");
    auto type = duckdb_create_logical_type(DUCKDB_TYPE_INTEGER);
    duckdb_logical_type columns[] = {type, type};
    auto chunk = duckdb_create_data_chunk(columns, 2);
    auto slot = static_cast<int32_t *>(duckdb_vector_get_data(duckdb_data_chunk_get_vector(chunk, 0)));
    auto data = static_cast<int32_t *>(duckdb_vector_get_data(duckdb_data_chunk_get_vector(chunk, 1)));
    for (size_t start = 0; start < words.size(); start += duckdb_vector_size()) {
        auto n = std::min<size_t>(duckdb_vector_size(), words.size() - start);
        for (size_t j = 0; j < n; ++j) {
            slot[j] = start + j;
            data[j] = words[start + j];
        }
        duckdb_data_chunk_set_size(chunk, n);
        if (duckdb_append_data_chunk(writer, chunk))
            throw std::runtime_error("Could not append order");
    }
    duckdb_destroy_data_chunk(&chunk);
    duckdb_destroy_logical_type(&type);
    if (duckdb_appender_destroy(&writer))
        throw std::runtime_error("Could not flush order");
}

string literal(const fs::path &path) {
    string quoted = "'";
    for (char c : path.generic_string()) quoted += c == '\'' ? "''" : string(1, c);
    return quoted + "'";
}

void export_order(Database &db, const string &chain, int seed, const fs::path &path) {
    db.execute("COPY (SELECT '" + chain + "' AS chain, " + std::to_string(seed) +
               " AS seed, slot0, (word & 16777215) - slot0 AS ref_offset,"
               " ((word >> 24) & 3)::UTINYINT AS flat,"
               " ((word >> 26) & 3)::UTINYINT AS martingale,"
               " ((word >> 28) & 3)::UTINYINT AS dalembert"
               " FROM original ORDER BY slot0) TO " + literal(path) +
               " (FORMAT PARQUET, COMPRESSION ZSTD, PARQUET_VERSION V2)");
}

void check_order(Database &db, const fs::path &file) {
    db.execute("WITH saved AS (SELECT slot0, slot0+ref_offset + (flat::INT<<24)"
               " + (martingale::INT<<26) + (dalembert::INT<<28) AS word"
               " FROM read_parquet(" + literal(file) + ")),"
               " difference AS (FROM original EXCEPT ALL FROM saved)"
               " SELECT IF((SELECT count(*) FROM original)=(SELECT count(*) FROM saved)"
               " AND NOT EXISTS(FROM difference),true,error('Order changed in transit'))");
}

int main(int argc, char **argv) {
    try {
        if (argc != 4) throw std::runtime_error("Usage: pack_orders BTC|BCH input_directory output_directory");
        const string chain = argv[1];
        if (chain != "BTC" && chain != "BCH") throw std::runtime_error("Unknown chain");
        uint32_t first = 1;
        if (*reinterpret_cast<uint8_t *>(&first) != 1) throw std::runtime_error("Input needs a little-endian host");
        fs::create_directories(argv[3]);
        Database db;
        db.execute("SET threads=8; SET memory_limit='32GB'");
        for (int seed = chain == "BCH" ? -3 : -2; seed <= 200; ++seed) {
            const string name = chain + std::to_string(seed);
            auto words = read_words(fs::path(argv[2]) / (name + ".bin"));
            const fs::path output = fs::path(argv[3]) / (name + ".parquet");
            db.execute("CREATE OR REPLACE TEMP TABLE original(slot0 INTEGER, word INTEGER)");
            append(db, words);
            if (!fs::exists(output)) export_order(db, chain, seed, output);
            check_order(db, output);
            std::cout << name << "," << words.size() << "," << fs::file_size(output) << std::endl;
        }
    } catch (const std::exception &error) {
        std::cerr << error.what() << std::endl;
        return 1;
    }
}
