import struct


# any number to bytes
def convert_int_to_2bytes(number):
    return struct.pack("H", number)


def convert_int_to_1bytes(number):
    return struct.pack("B", number)


def convert_bytes_to_list_bytes(byte_representation):
    return list(byte_representation)


def float_to_1_2decs(f_number):
    a = int(f_number)
    b = int((f_number - a) * 1000)
    a_byte = convert_int_to_1bytes(a)
    b_bytes = convert_int_to_2bytes(b)
    return convert_bytes_to_list_bytes(a_byte) + convert_bytes_to_list_bytes(b_bytes)


def float_to_2_2decs(f_number):
    a = int(f_number)
    b = int((f_number - a) * 1000)
    a_bytes = convert_int_to_2bytes(a)
    b_bytes = convert_int_to_2bytes(b)
    return convert_bytes_to_list_bytes(a_bytes) + convert_bytes_to_list_bytes(b_bytes)


def float_to_1_2bytes(f_number):
    return convert_list_dec_to_hex(float_to_1_2decs(f_number))


def float_to_2_2bytes(f_number):
    return convert_list_dec_to_hex(float_to_2_2decs(f_number))


def list_1_2bytes_to_float(list_bytes):
    a_byte = list_bytes[0]
    b_bytes = list_bytes[1:]
    a = struct.unpack("B", bytes([a_byte]))[0]
    b = struct.unpack("H", bytes(b_bytes))[0]
    return a + b / 1000


def list_2_2bytes_to_float(list_bytes):
    a_bytes = list_bytes[:2]
    b_bytes = list_bytes[2:]
    a = struct.unpack("H", bytes(a_bytes))[0]
    b = struct.unpack("H", bytes(b_bytes))[0]
    return a + b / 1000


def convert_list_dec_to_hex(list_dec):
    return [hex(i) for i in list_dec]


if __name__ == "__main__":
    float_number = 12.345
    print(float_to_1_2decs(float_number))
    print(list_1_2bytes_to_float(float_to_1_2decs(float_number)))
    float_number2 = 356.778
    print(float_to_2_2decs(float_number2))
    print(list_2_2bytes_to_float(float_to_2_2decs(float_number2)))
    print(convert_list_dec_to_hex([100, 1, 10, 3]))
