# sedategenerator_v2

A solar eclipse date generator that returns a csv style formatting and with upgraded performance by claude. The format is:
Datetime in UT1,Datetime in TT,Delta T in seconds,Datetime T0 in TT,x0,x1,x2,x3,y0,y1,y2,y3,d0,d1,d2,d3,l10,l11,l12,l13,l20,l21,l22,l23,u0,u1,u2,u3,tanf1,tanf2

To run the script, type `python (or python3 depending on your machine) main.py --start {start year in int} --end {end year in int and not the same as start year} --step {step to find eclipses in seconds in int}`

Python modules required are `skyfield vector scipy`

Note that the input years are in UT1

`--step` only sets the first coarse pass of the search (kept between 600 and 3600 seconds); every eclipse is then refined to the second, so it does not change the results. `--workers` optionally sets the number of processes (default: all CPU cores).
