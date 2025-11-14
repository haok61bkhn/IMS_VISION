import serial
from .plc_tools import float_to_2_2bytes, float_to_1_2bytes
import time
import os


class PLC:
    def __init__(self, port, baudrate, timeout):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        self.head_tail_row = [hex(0x03), hex(0x0C)]
        self.head_tail_success = [hex(0x05), hex(0x0E)]
        self.head_tail_value_1 = [hex(0x08), hex(0x0A)]
        self.head_tail_value_2 = [hex(0x02), hex(0x0B)]
        self.result_map = {True: hex(0x00), False: hex(0x01)}
        self.success = hex(0x01)

    def clear(self):
        self.ser.flushInput()

    def sent_success(self):
        print("sent_success")
        data = [self.head_tail_success[0], self.success, self.head_tail_success[1]]
        self.send(data)

    def sent_row(self, row):
        print("sent_row")
        # convert row int to hex
        row = hex(row)
        data = [self.head_tail_row[0], row, self.head_tail_row[1]]
        self.send(data)

    def sent_value_1(self, value_1):
        print("sent_value_1")
        data = [
            self.head_tail_value_1[0],
            hex(value_1[0]),
            hex(value_1[1]),
            hex(value_1[2]),
            hex(value_1[3]),
            self.head_tail_value_1[1],
        ]
        self.send(data)

    def sent_value_2(self, value_2):
        print("sent_value_2")

        data = [
            self.head_tail_value_2[0],
            hex(value_2[0]),
            hex(value_2[1]),
            hex(value_2[2]),
            hex(value_2[3]),
            self.head_tail_value_2[1],
        ]
        self.send(data)

    def get_main_plc_port(self):
        by_id_path = "/dev/serial/by-id"
        if not os.path.exists(by_id_path):
            return None

        ports_map = {}
        for dev in os.listdir(by_id_path):
            full_path = os.path.join(by_id_path, dev)
            real_dev = os.path.realpath(full_path)
            ports_map[dev] = real_dev

        for name, tty in ports_map.items():
            # if "-if00" in name and "_D" not in name:
            for p in serial.tools.list_ports.comports():
                if p.device == tty:
                    return p.device
        return None

    def send(self, data):
        int_values = [int(x, 16) for x in data]
        byte_data = bytes(int_values)
        self.ser.write(byte_data)

    def receive(self, size):
        return self.ser.read(size=size)  # list of bytes(hex)

    def read_with_end(self, end_signal):
        rcvd_now = self.ser.read_until(end_signal)
        return bytearray(rcvd_now)

    def reconnect(self):
        ports = self.get_main_plc_port()
        if ports is None:
            return False
        else:
            self.port = ports
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            return True

    def logout(self):
        self.ser.close()
