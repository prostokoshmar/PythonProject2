"""Example script with RP100 and E4980AL.

A example script for an experiment using a Razorbill Instruments RP100
power supply and a Keysight E4980AL LCR meter. The user is prompted
for a temperature and a file path, then the script works through a list
of voltages and records the time, voltage, and displacement to the file.

The capacitance, dissipation factor, and excitation voltage are also
recorded as they can be useful for troubleshooting

The temperature is used to check that the chosen voltages are within the
permitted levels for a Razorbill Instruments strain cell at the
user-specified temperature.

Written by Razorbill Instruments in Python 3.11. Visit our website at
www.razorbillinstruments.com/ for beginner freindly documentation on how
to use and extend this script.

The numbers in the comments '# xx' are for the benfit of somone using the
aditional documentation

Version 1.0
"""


# 01 Imports
import pyvisa  # Visa handles communication with instruments
import time
import csv  # csv is a helper for writing data to the file
import tkinter  # tkinter draws the pop-up dialogs for temperature and filename
import tkinter.filedialog  # needed due to the structure of the tkinter module
import numpy


# 02 Data entry
# Instrument addresses, see documentation for how to find them:
RP100_ADDR = 'COM5'
METER_ADDR = 'USB0::0x2A8D::0x2F01::MY54408716::INSTR'

# These three values come from the strain cell's calibration sheet
ALPHA = 53.12
D0 = 52.94
CP = 0.0750

# these 5 values are from the 2nd page of the calibration sheet
a = -2.22
b = -0.00102
c = 8.64e-5
d = -4.86e-7
e = 6.78e-10

# Voltages are entered as a list of lists [ch1, ch2]. You can have as
# many lines as you need
voltages = numpy.array([[0, 0],
                        [10, -10],
                        [20, -20],
                        [10, -10],
                        [0, 0]])

repeats = 5  # the number of repeat measurements to take at each voltage


# 03 Getting temperature from the user
tk_root = tkinter.Tk()
tk_root.withdraw()
temperature = tkinter.simpledialog.askfloat('', 'Enter Temperature in K')


# 04 enforce the voltage limits
# These if statements reproduce the voltage limit curves from the strain
# cell manual
if temperature > 100:
    v_max = 120
else:
    v_max = (-4 / 5) * temperature + 200
if temperature > 225:
    v_min = -20
else:
    v_min = (4 / 5) * temperature - 200

# Check the voltage limits and rasie an error if violated
v_peak = numpy.max(voltages)
v_trough = numpy.min(voltages)
if v_peak > v_max:
    raise ValueError(f'Requested voltage {v_peak} is too high. The maximum'
                     f' permitted voltage at {temperature} K is {v_max}')
if v_trough < v_min:
    raise ValueError(f'requested voltage {v_trough} is too low. The minimum '
                     f'permitted voltage at {temperature} K is {v_min}')


# 05 Open connections to instruments
resource_manager = pyvisa.ResourceManager()
power_supply = resource_manager.open_resource(RP100_ADDR)
meter = resource_manager.open_resource(METER_ADDR)


# 06 set up the instruments
power_supply.write('OUTP1 1')
power_supply.write('OUTP2 1')
power_supply.write('SOUR1:VOLT:SLEW 100')
power_supply.write('SOUR2:VOLT:SLEW 100')

meter.write('FREQ 100000')
meter.write('FUNC:IMP:TYPE CPD')
meter.write('VOLT:LEV 2')
meter.write('APER LONG')


# 07 Pop up a box to select the file name. Add '.csv' if necessary.
filename = tkinter.filedialog.asksaveasfilename()
if not filename.endswith('.csv'):
    filename = filename + '.csv'

# 08 open the file and write the column headdings
file = open(filename, 'w', newline='')
writer = csv.writer(file)
writer.writerow(['Time Elapsed (S)', 'PZ drive voltage CH1 (V)',
                 'PZ drive voltage CH2 (V)', 'Capacitance (pF)', 'Loss (D)',
                 'LCR excitation voltage (V)', 'Displacement (um)'])


# 09 Data acquisition functions

def get_capacitance():
    """Get a capacitance measurement from the LCR meter and convert to pF.

    The LCR meter also returns the dissipation factor D, which we will also
    record in case it is useful for troubleshooting
    """
    reply = meter.query('FETCH?')
    # The meter returns a comma separated list for this query
    chunks = reply.split(',')
    cap = float(chunks[0]) * 1e12  # Convert from F to pF
    d = float(chunks[1])
    return cap, d


def get_exvolt():
    """Get an excitation voltage measurement from the LCR meter."""
    reply = meter.query('FETC:SMON:VAC?')
    exvolt = float(reply)
    return exvolt


def get_displacement(cap, t):
    """Calculate the displacement from the capacitance.

    This function has two parts: apply the capacitance to displacement
    conversion; and then apply the temperature offset
    """
    disp = ALPHA/(cap-CP) - D0
    t_offset = a + b * t + c * t**2 + d * t**3 + e * t**4
    corrected_disp = disp + t_offset
    return corrected_disp


# 10 record the start time
start_time = time.time()


# 11 perform the experiment
for row in voltages:
    power_supply.write(f'SOUR1:VOLT {row[0]}')
    power_supply.write(f'SOUR2:VOLT {row[1]}')
    time.sleep(5)  # Allow time for the piezos to creep after a move
    for rep in range(repeats):
        time_elapsed = time.time() - start_time
        cap, d = get_capacitance()
        disp = get_displacement(cap, temperature)
        exvolt = get_exvolt()
        writer.writerow([time_elapsed, row[0], row[1], cap, d, exvolt, disp])
        time.sleep(0.5)  # Delay so that the lcr meter has a new measuremnt


# 12 shut down the instruments
power_supply.write('SOUR1:VOLT 0')
power_supply.write('SOUR2:VOLT 0')
time.sleep(2)  # Allow time to reach zero
power_supply.write('OUTP1 0')
power_supply.write('OUTP2 0')


# 13 close connections and end programs
tk_root.destroy()
power_supply.close()
meter.close()
resource_manager.close()
file.close()
