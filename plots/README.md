# AstroScope Plotting Module

This module provides a comprehensive set of plotting utilities for the AstroScope application. It is designed to handle both desktop and mobile platforms while maintaining consistent output quality and performance.

## Night charts

Run a desktop planner from the project directory with Matplotlib installed. For example, to see the repeated local hour when European summer time ends, run

```sh
python3 astromultinightplanner.py --date 2026-10-24 --location cavriglia --scope dwarf_mini --mount eq --schedule best_imaging_window --mosaic --quarters
```

The chart opens with the scheduled targets in time order. **Next** and **Previous** step through eight targets at a time. Remaining choices follow in descending imaging score. Use **--mosaic-only** to restrict the plot to groups, or omit **--quarters** for a single sky panel.

- The left charts show true azimuth clockwise from north and altitude in degrees. Teal shows the opening before adding clearance or checking the sensor. Dark cutouts are exclusions. A colored outline shows the projected native field or panel envelope at one representative clear position per panel.
- The right chart shows altitude by local hour over the entire night. Bright portions of both charts follow the planner's full-field windows. The faint lines show where the same targets travel outside those windows. The dashed line traces the Moon.
- The lower chart shows all clear intervals for each listed target, solid scheduled exposures and a gold line for Moon interference. Bars use the actual planner intervals. The curves sample the sky every three minutes and at interval endpoints.
- The horizontal time scale measures elapsed time. Local clock labels skip the missing spring hour and distinguish the repeated autumn hour by time zone. The four sky panels span equal elapsed durations.

The command uses the selected setup from `observatory.json`. The console's **--report-only** option skips all Matplotlib imports. The mobile app uses its own chart renderer.

## Directory Structure

```
plots/
├── __init__.py
├── night.py             # Night planner desktop dashboard
├── base.py              # Base plotting utilities and common functions
├── trajectory/          # Trajectory plotting functions
├── visibility/          # Visibility chart functions
├── mosaic/             # Mosaic plotting functions
├── weekly/             # Weekly analysis plotting functions
└── utils/              # Utility functions and verification tools
```

## Features

- Common plotting utilities and configurations
- Platform-specific adaptations (desktop/mobile)
- Automated plot verification system
- Consistent styling and formatting
- Performance optimization for mobile devices

## Usage

### Basic Plot Setup

```python
from plots.base import setup_plot, PlotConfig

# Create a plot with default settings
fig, ax = setup_plot()

# Or with custom configuration
config = PlotConfig(
    figure_size=(12, 8),
    dpi=150,
    font_size=14,
    style='seaborn'
)
fig, ax = setup_plot(config)
```

### Alt-Az Plot Setup

```python
from plots.base import setup_altaz_plot

# Create an Alt-Az plot with proper axis labels and grid
fig, ax = setup_altaz_plot()
```

### Plot Verification

```python
from plots.utils.verification import PlotVerifier

# Initialize verifier
verifier = PlotVerifier()

# Verify a plot function
result = verifier.verify_plot(my_plot_function)

# Verify plot metadata
metadata = {
    'title': 'My Plot',
    'data_points': 100
}
result = verifier.verify_metadata(my_plot_function, metadata)
```

## Testing

Run the test suite with:

```bash
pytest tests/
```

For coverage report:

```bash
pytest --cov=plots tests/
```

## Contributing

1. Follow the established directory structure
2. Add appropriate tests for new functionality
3. Update documentation as needed
4. Ensure mobile compatibility
5. Run the test suite before submitting changes

## Notes

- Each plot type has its own module for better organization
- Mobile adaptations are implemented alongside desktop functions
- The verification system ensures consistency across platforms
- Performance is optimized for both desktop and mobile use 