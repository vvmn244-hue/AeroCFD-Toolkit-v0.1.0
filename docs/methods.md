# Methods and checks

Use SI units and angles in degrees. Air defaults to γ = 1.4 and R = 287.05 J/(kg K).

## Four-digit sections

`naca4("2412", panels=100, chord=1.0, closed=True)` interprets the digits as 2% maximum camber at 40% chord and 12% nominal thickness. Preserve leading zeros in symmetric profiles such as `"0012"`. For N panels per side the 2N + 1 points start at the upper trailing edge, pass through the leading edge once and return along the lower surface.

The chord stations are x = (1 − cos(iπ/N))/2. On each side of the maximum camber location p, the dimensionless mean line is y = m[1 − ((x − p)/d)²]. Here d is p forward of the maximum and 1 − p aft of it. For a symmetric profile, the mean line and its slope are zero. Thickness offsets follow the local normal. The closed option changes the fourth-order coefficient in the conventional 5t polynomial from −0.1015 to −0.1036. Select `--open-te` for the finite trailing edge.

Check the geometry before meshing. Some tools want the repeated endpoint removed. High camber or thickness combinations may give unusable sections even with valid digits.

Public Domain Aeronautical Software describes the [mean line](https://www.pdas.com/naca456mean2.html) and [thickness distribution](https://www.pdas.com/naca456thick4.html).

## Loads and surface pressure

For a fixed density ρ in kg/m³, speed U in m/s and reference area S in m², the reference force is qS = ρU²S/2. If θ is the flow direction, drag follows (cos θ, sin θ) and lift follows (−sin θ, cos θ). Project the force in newtons onto those directions and divide by qS. The reference angle is the direction of fluid velocity in the supplied coordinate system. A body pitch angle may require a sign change.

For a simple closed 2D contour, provide Cp = (p − p∞)/q at each node, including the repeated endpoint. On a counterclockwise panel the force coefficient increment is the panel-average Cp multiplied by (−Δy, Δx)/chord. Orientation is detected from signed area. Straight panels and linear pressure interpolation are assumed. The user must ensure the contour does not cross itself. Add shear separately if total drag is needed. A constant Cp cancels on a closed contour.

See NASA Glenn on [lift coefficients](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/lift-coefficient/) and [drag coefficients](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-coefficient/).

## Compressible flow

For a calorically perfect gas define τ = 1/[1 + (γ − 1)M²/2]. The static-to-total ratios are T/T₀ = τ, p/p₀ = τ^(γ/(γ − 1)) and ρ/ρ₀ = τ^(1/(γ − 1)). The area relation is

```text
A/A* = (1/M) [ 2/(γ + 1) (1 + (γ − 1) M²/2) ]^((γ + 1)/(2(γ − 1)))
```

The inverse uses bisection on the chosen monotonic branch. Both branches meet at M = 1. The inverse becomes sensitive to input rounding there. The supported numerical interval is 1 < γ ≤ 2 with 0 ≤ M ≤ 50 for static ratios and 10⁻¹⁰ ≤ M ≤ 50 for area calculations. High-temperature changes in gas properties can invalidate the constant-γ model much earlier. At rest the CLI omits the divergent area ratio.

See [NASA Glenn's isentropic flow equations](https://www.grc.nasa.gov/www/k-12/airplane/isentrop.html).

## Circular nozzle

Supply positive mass flow in kg/s, absolute stagnation pressure in Pa, stagnation temperature in K and a supersonic design exit Mach number. Use the isentropic ratios at Mach 1 to obtain throat pressure and temperature. The ideal sonic mass flux is p★ √[γ/(RT★)]. Divide mass flow by this flux for throat area, multiply by the area ratio for exit area and use D = √(4A/π) for circular diameters. The exit velocity is Mₑ √(γRTₑ). The field `exit_speed_ms` is in m/s.

At the design point, ambient pressure matches the reported exit pressure. This calculation does not determine the operating regime for a specified back pressure or produce a wall contour. It omits boundary layers, shocks, separation and heat transfer. Tests independently recover mass flow at the exit and check the energy balance.

See [NASA Glenn on mass flow and choking](https://www.grc.nasa.gov/www/k-12/airplane/mflchk.html).

## Time statistics

`summarize` expects strictly increasing times and finite force samples. Map case-sensitive headings with `columns=("Time", "Fx", "Fy")`. Additional named columns are ignored. Convert raw solver logs to comma-separated values first. Concatenated restarts with repeated timestamps must be reconciled before analysis.

Within the selected window, coefficients vary linearly between samples. A step of duration h between a and b contributes h(a + b)/2 to the integral. Divide by the total time for the mean. Subtract that mean from the samples and denote the centered endpoint values by u and v. The integral of their squared linear interpolant is h(u² + uv + v²)/3. Sum over steps, divide by duration and take the square root to obtain fluctuation RMS.

For a ramp from 0 to 3 over three seconds the mean is 1.5 and the fluctuation RMS is 3/√12, regardless of where intermediate samples of the same line are inserted. The test suite checks this case. Short sampling windows and under-resolved signals can still bias a CFD analysis. Compare several windows before interpreting a mean as statistically stationary.
