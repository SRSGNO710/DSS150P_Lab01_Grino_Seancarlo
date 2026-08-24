import struct

TYPE_NAMES = {
    0: "BOOLEAN", 1: "INT32", 2: "INT64", 3: "INT96",
    4: "FLOAT", 5: "DOUBLE", 6: "BYTE_ARRAY", 7: "FIXED_LEN_BYTE_ARRAY",
}
CONVERTED_TYPE_NAMES = {
    0: "UTF8", 1: "MAP", 2: "MAP_KEY_VALUE", 3: "LIST", 4: "ENUM",
    5: "DECIMAL", 6: "DATE", 7: "TIME_MILLIS", 8: "TIME_MICROS",
    9: "TIMESTAMP_MILLIS", 10: "TIMESTAMP_MICROS", 11: "UINT_8",
    12: "UINT_16", 13: "UINT_32", 14: "UINT_64", 15: "INT_8",
    16: "INT_16", 17: "INT_32", 18: "INT_64", 19: "JSON", 20: "BSON",
    21: "INTERVAL",
}

class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def read_byte(self):
        b = self.data[self.pos]
        self.pos += 1
        return b

    def read_varint(self):
        result = 0
        shift = 0
        while True:
            b = self.read_byte()
            result |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        return result

    def read_zigzag(self):
        n = self.read_varint()
        return (n >> 1) ^ -(n & 1)

    def read_bytes(self, n):
        b = self.data[self.pos:self.pos + n]
        self.pos += n
        return b


COMPACT_TYPES = {
    1: "BOOLEAN_TRUE", 2: "BOOLEAN_FALSE", 3: "BYTE", 4: "I16", 5: "I32",
    6: "I64", 7: "DOUBLE", 8: "BINARY", 9: "LIST", 10: "SET", 11: "MAP",
    12: "STRUCT",
}


def read_struct(r):
    """Return dict: field_id -> value. Nested structs return dicts too."""
    fields = {}
    last_fid = 0
    while True:
        header = r.read_byte()
        if header == 0:
            break
        delta = (header & 0xF0) >> 4
        ctype = header & 0x0F
        if delta == 0:
            fid = r.read_zigzag()
        else:
            fid = last_fid + delta
        last_fid = fid
        val = read_value(r, ctype)
        fields[fid] = val
    return fields


def read_value(r, ctype):
    tname = COMPACT_TYPES.get(ctype)
    if tname == "BOOLEAN_TRUE":
        return True
    if tname == "BOOLEAN_FALSE":
        return False
    if tname == "BYTE":
        return r.read_byte()
    if tname in ("I16", "I32", "I64"):
        return r.read_zigzag()
    if tname == "DOUBLE":
        b = r.read_bytes(8)
        return struct.unpack("<d", b)[0]
    if tname == "BINARY":
        ln = r.read_varint()
        return r.read_bytes(ln)
    if tname in ("LIST", "SET"):
        header = r.read_byte()
        size = (header & 0xF0) >> 4
        etype = header & 0x0F
        if size == 15:
            size = r.read_varint()
        return [read_value(r, etype) for _ in range(size)]
    if tname == "STRUCT":
        return read_struct(r)
    if tname == "MAP":
        size = r.read_varint()
        result = []
        if size > 0:
            kv_header = r.read_byte()
            ktype = (kv_header & 0xF0) >> 4
            vtype = kv_header & 0x0F
            for _ in range(size):
                k = read_value(r, ktype)
                v = read_value(r, vtype)
                result.append((k, v))
        return result
    raise ValueError(f"Unknown compact type {ctype}")


def parse_parquet_footer(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"PAR1" and data[-4:] == b"PAR1", "not a parquet file"
    footer_len = struct.unpack("<I", data[-8:-4])[0]
    footer = data[-8 - footer_len:-8]
    r = Reader(footer)
    meta = read_struct(r)
    # FileMetaData thrift field ids (parquet.thrift):
    # 1: version, 2: schema (list<SchemaElement>), 3: num_rows,
    # 4: row_groups (list<RowGroup>), 5: key_value_metadata, 6: created_by
    result = {
        "version": meta.get(1),
        "num_rows": meta.get(3),
        "created_by": meta.get(6).decode("utf-8", "replace") if meta.get(6) else None,
        "schema": [],
        "row_groups": len(meta.get(4, [])),
        "columns": {},
    }
    schema_elements = meta.get(2, [])
    for el in schema_elements[1:]:  # skip root element (field 0)
        name = el.get(4, b"").decode("utf-8", "replace")
        ptype = TYPE_NAMES.get(el.get(1)) if el.get(1) is not None else None
        ctype = CONVERTED_TYPE_NAMES.get(el.get(6)) if el.get(6) is not None else None
        rep = {0: "REQUIRED", 1: "OPTIONAL", 2: "REPEATED"}.get(el.get(3))
        result["schema"].append({
            "name": name, "physical_type": ptype,
            "logical_type": ctype, "repetition": rep,
        })

    # Pull per-column stats from first row group's column chunks (field 4 in RowGroup -> list<ColumnChunk>)
    row_groups = meta.get(4, [])
    col_stats = {}
    for rg in row_groups:
        chunks = rg.get(1, [])  # RowGroup field 1: columns (list<ColumnChunk>)
        for ch in chunks:
            col_meta = ch.get(3)  # ColumnChunk field 3: meta_data (ColumnMetaData)
            if not col_meta:
                continue
            path_in_schema = col_meta.get(3, [])  # field 3: path_in_schema list<string>
            col_name = ".".join(
                (p.decode("utf-8", "replace") if isinstance(p, (bytes, bytearray)) else str(p))
                for p in path_in_schema
            )
            num_values = col_meta.get(5)  # field 5: num_values
            stats = col_meta.get(12)  # field 12: statistics (Statistics struct)
            entry = col_stats.setdefault(col_name, {"num_values": 0, "null_count": 0,
                                                      "min": None, "max": None})
            if num_values:
                entry["num_values"] += num_values
            if stats:
                nc = stats.get(3)
                if nc:
                    entry["null_count"] += nc
                mn = stats.get(6) if stats.get(6) is not None else stats.get(2)  # min_value / min
                mx = stats.get(5) if stats.get(5) is not None else stats.get(1)  # max_value / max
                if mn is not None:
                    entry["min"] = mn
                if mx is not None:
                    entry["max"] = mx
    result["columns"] = col_stats
    return result


def decode_bytes_by_type(raw, physical_type, logical_type):
    if raw is None:
        return None
    try:
        if physical_type == "BYTE_ARRAY":
            return raw.decode("utf-8", "replace")
        if physical_type == "INT32":
            v = struct.unpack("<i", raw)[0]
            if logical_type in ("DATE",):
                import datetime
                return (datetime.date(1970, 1, 1) + datetime.timedelta(days=v)).isoformat()
            return v
        if physical_type == "INT64":
            v = struct.unpack("<q", raw)[0]
            if logical_type in ("TIMESTAMP_MILLIS",):
                import datetime
                return datetime.datetime.utcfromtimestamp(v / 1000).isoformat()
            if logical_type in ("TIMESTAMP_MICROS",):
                import datetime
                return datetime.datetime.utcfromtimestamp(v / 1_000_000).isoformat()
            return v
        if physical_type == "DOUBLE":
            return struct.unpack("<d", raw)[0]
        if physical_type == "FLOAT":
            return struct.unpack("<f", raw)[0]
        if physical_type == "BOOLEAN":
            return bool(raw[0]) if raw else None
    except Exception:
        return raw
    return raw


def read_page_header_and_data(data, offset):
    """Read one PageHeader (thrift compact) starting at offset, return (header_dict, page_data_bytes, next_offset)."""
    r = Reader(data)
    r.pos = offset
    header = read_struct(r)
    data_start = r.pos
    compressed_size = header.get(3)  # PageHeader field 3: compressed_page_size
    page_bytes = data[data_start:data_start + compressed_size]
    next_offset = data_start + compressed_size
    return header, page_bytes, next_offset


def decode_plain_column(path, physical_type, logical_type, data_page_offset, num_values, codec):
    with open(path, "rb") as f:
        raw = f.read()
    header, page_bytes, _ = read_page_header_and_data(raw, data_page_offset)
    if codec != 0:
        return None  # compressed; not handled by this mini reader
    values = []
    pos = 0
    if physical_type == "BYTE_ARRAY":
        for _ in range(num_values):
            ln = struct.unpack_from("<i", page_bytes, pos)[0]
            pos += 4
            v = page_bytes[pos:pos + ln].decode("utf-8", "replace")
            pos += ln
            values.append(v)
    elif physical_type == "INT32":
        for _ in range(num_values):
            v = struct.unpack_from("<i", page_bytes, pos)[0]
            pos += 4
            if logical_type == "DATE":
                import datetime
                v = (datetime.date(1970, 1, 1) + datetime.timedelta(days=v)).isoformat()
            values.append(v)
    elif physical_type == "INT64":
        for _ in range(num_values):
            v = struct.unpack_from("<q", page_bytes, pos)[0]
            pos += 8
            values.append(v)
    elif physical_type == "DOUBLE":
        for _ in range(num_values):
            v = struct.unpack_from("<d", page_bytes, pos)[0]
            pos += 8
            values.append(v)
    elif physical_type == "FLOAT":
        for _ in range(num_values):
            v = struct.unpack_from("<f", page_bytes, pos)[0]
            pos += 4
            values.append(v)
    elif physical_type == "BOOLEAN":
        # bit-packed, 1 bit per value
        for i in range(num_values):
            byte = page_bytes[i // 8]
            bit = (byte >> (i % 8)) & 1
            values.append(bool(bit))
    else:
        return None
    return values


def read_all_columns(path):
    """Return dict col_name -> list of python values, for uncompressed/plain columns."""
    meta = parse_parquet_footer(path)
    with open(path, "rb") as f:
        raw = f.read()
    r = Reader(raw)
    footer_len = struct.unpack("<I", raw[-8:-4])[0]
    footer = raw[-8 - footer_len:-8]
    fr = Reader(footer)
    full_meta = read_struct(fr)
    row_groups = full_meta.get(4, [])
    schema_by_name = {s["name"]: s for s in meta["schema"]}
    columns = {}
    for rg in row_groups:
        chunks = rg.get(1, [])
        for ch in chunks:
            col_meta = ch.get(3)
            path_in_schema = col_meta.get(3, [])
            col_name = ".".join(
                (p.decode("utf-8", "replace") if isinstance(p, (bytes, bytearray)) else str(p))
                for p in path_in_schema
            )
            num_values = col_meta.get(5)
            codec = col_meta.get(4)
            data_page_offset = col_meta.get(9)
            sch = schema_by_name.get(col_name, {})
            vals = decode_plain_column(path, sch.get("physical_type"), sch.get("logical_type"),
                                        data_page_offset, num_values, codec)
            columns.setdefault(col_name, [])
            if vals is not None:
                columns[col_name].extend(vals)
    return columns


if __name__ == "__main__":
    import sys
    import json
    path = sys.argv[1] if len(sys.argv) > 1 else "lab/data/raw/products.parquet"
    meta = parse_parquet_footer(path)
    print("version:", meta["version"])
    print("created_by:", meta["created_by"])
    print("num_rows:", meta["num_rows"])
    print("row_groups:", meta["row_groups"])
    print("\nschema:")
    for s in meta["schema"]:
        print(" ", s)
    print("\ncolumn stats:")
    for name, st in meta["columns"].items():
        schema_el = next((s for s in meta["schema"] if s["name"] == name), {})
        mn = decode_bytes_by_type(st["min"], schema_el.get("physical_type"), schema_el.get("logical_type"))
        mx = decode_bytes_by_type(st["max"], schema_el.get("physical_type"), schema_el.get("logical_type"))
        print(f"  {name}: num_values={st['num_values']} null_count={st['null_count']} min={mn!r} max={mx!r}")
