"""
Desktop trajectory plotting functions for AstroScope application.
This module provides trajectory plotting functions optimized for desktop display.
"""

import matplotlib.pyplot as plt
import numpy as np
from datetime import timedelta
from matplotlib.patches import Rectangle
import logging

from ..utils.common import (
    get_abbreviated_name, 
    calculate_label_offset, 
    find_optimal_label_position,
    configure_azimuth_axis,
    get_visible_azimuth_segments,
    hour_marker_format,
    split_trajectory_by_azimuth_wrap,
    transform_azimuths_for_display
)

# Import astronomy functions
from astronomy import (
    calculate_altaz, calculate_moon_position, calculate_sun_position, is_visible, is_near_moon,
    utc_to_local, local_to_utc, get_local_timezone, find_visibility_window
)
from astronomy.visibility import get_twilight_angle

# Import configuration constants
from config.settings import (
    COLOR_MAP, MIN_ALT, MAX_ALT, MIN_AZ, MAX_AZ,
    GRID_ALPHA, VISIBLE_REGION_ALPHA,
    MOON_TRAJECTORY_COLOR, MOON_LINE_WIDTH, MOON_MARKER_COLOR, 
    MOON_MARKER_SIZE, MOON_INTERFERENCE_COLOR,
    MULTI_NIGHT_COLOR, MULTI_NIGHT_VISUAL_INDICATOR
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def plot_object_trajectory(ax, obj, start_time, end_time, color, existing_positions=None,
                           schedule=None, use_margins=True, *, show_legend=True, compact=False):
    """
    Plot trajectory with moon proximity checking and legend.
    Elements are plotted in specific z-order:
    1. Base trajectory (z=1)
    2. Moon interference segments (z=2)
    3. Hour markers (z=3)
    4. Hour labels (z=4)
    5. Object name (z=5)
    
    Parameters:
    -----------
    ax : matplotlib.axes.Axes
        Axes to plot on
    obj : CelestialObject
        Object to plot trajectory for
    start_time : datetime
        Start time for trajectory
    end_time : datetime
        End time for trajectory
    color : str
        Color for trajectory and markers
    existing_positions : list, optional
        List of existing label positions to avoid overlap
    schedule : list, optional
        List of scheduled observations [(start, end, obj), ...] for label styling
    """
    times = []
    alts = []
    azs = []
    moon_times, moon_alts, moon_azs = [], [], []
    hour_times, hour_alts, hour_azs = [], [], []
    is_scheduled = any(target is obj for _, _, target in schedule or [])

    # Reuse the planner's windows. A standalone trajectory (without a plan)
    # still applies the configured darkness and field checks.
    start_time, end_time = local_to_utc(start_time), local_to_utc(end_time)
    hour_format = hour_marker_format(start_time, end_time)
    twilight = get_twilight_angle()
    planned = hasattr(obj, 'visibility_periods')
    if planned:
        windows = find_visibility_window(obj, utc_to_local(start_time), utc_to_local(end_time),
                                         use_margins=use_margins)
    else:
        windows = [(start_time, end_time)]

    # Keep the planner's datetime-based moon periods intact for later charts.
    moon_periods = getattr(obj, 'moon_influence_periods', None)
    if moon_periods is not None and all(hasattr(a, 'tzinfo') for a, _ in moon_periods):
        moon_periods = [(local_to_utc(a), local_to_utc(b)) for a, b in moon_periods]
    else:
        moon_periods = None

    for begin, finish in windows:
        current_time = local_to_utc(begin)
        stop = local_to_utc(finish)
        while current_time < stop:
            alt, az = calculate_altaz(obj, current_time)
            if planned or (is_visible(alt, az, use_margins) and
                           calculate_sun_position(current_time)[0] < twilight):
                times.append(current_time)
                alts.append(alt)
                azs.append(az)

                if moon_periods is None:
                    moon_alt, moon_az = calculate_moon_position(current_time)
                    near = moon_alt >= 0 and is_near_moon(
                        alt, az, moon_alt, moon_az, obj.magnitude, current_time)
                else:
                    near = any(a <= current_time < b for a, b in moon_periods)
                if near:
                    moon_times.append(current_time)
                    moon_alts.append(alt)
                    moon_azs.append(az)

                local_time = utc_to_local(current_time)
                if local_time.minute == 0:
                    hour_times.append(local_time)
                    hour_alts.append(alt)
                    hour_azs.append(az)
            current_time += timedelta(minutes=1)

    if azs:
        plot_azs = transform_azimuths_for_display(azs, MIN_AZ, MAX_AZ)
        plot_hour_azs = transform_azimuths_for_display(hour_azs, MIN_AZ, MAX_AZ)

        # Determine line style and color based on object status
        line_style = '-'
        plot_color = color
        
        # Check if object is multi-night candidate
        if hasattr(obj, 'is_multi_night_candidate') and obj.is_multi_night_candidate:
            if MULTI_NIGHT_VISUAL_INDICATOR == 'dashed_lines':
                line_style = '--'
            plot_color = MULTI_NIGHT_COLOR
        elif not getattr(obj, 'sufficient_time', True):
            line_style = '--'
        
        # Plot base trajectory (lowest z-order), split across wrap jumps in display space
        for seg_az, seg_alt in split_trajectory_by_azimuth_wrap(plot_azs, alts, times=times):
            ax.plot(seg_az, seg_alt, line_style, color=plot_color, linewidth=1.5, alpha=0.3, zorder=1)
        
        moon_x = transform_azimuths_for_display(moon_azs, MIN_AZ, MAX_AZ)
        for seg_az, seg_alt in split_trajectory_by_azimuth_wrap(moon_x, moon_alts, times=moon_times):
            ax.plot(seg_az, seg_alt, line_style, color=MOON_INTERFERENCE_COLOR,
                    linewidth=2, zorder=2)

        # Batch plots finalize their legend once, after all targets are drawn.
        if show_legend:
            obj_name = get_abbreviated_name(obj.name)
            if obj_name not in ax.get_legend_handles_labels()[1]:
                ax.plot([], [], line_style, color=plot_color, linewidth=2, label=obj_name)
                if existing_positions is None:
                    ax.legend()

        # On crowded charts keep the hourly dots and use the time chart for labels.
        if compact:
            ax.plot(plot_hour_azs, hour_alts, 'o', color=plot_color, markersize=3, zorder=3)
            hour_times = []
        for t, az, alt in zip(hour_times, plot_hour_azs, hour_alts):
            ax.plot(az, alt, 'o', color=plot_color, markersize=6, zorder=3)
            ax.annotate(t.strftime(hour_format),
                       (az, alt),
                       xytext=(5, 5),
                       textcoords='offset points',
                       fontsize=8,
                       color=plot_color,
                       zorder=3)
        
        # Add abbreviated name near trajectory
        if existing_positions is None:
            existing_positions = []
            
        # Collect hour positions for avoiding overlap
        hour_positions = [(az, alt) for az, alt in zip(plot_hour_azs, hour_alts)]
        
        # Get existing labels from legend to avoid duplicates
        legend = ax.get_legend()
        existing_labels = [t.get_text() for t in legend.get_texts()] if legend else []
            
        label_pos_tuple = find_optimal_label_position(plot_azs, alts, hour_positions, existing_positions, existing_labels, margin=6)
        if label_pos_tuple and len(label_pos_tuple) >= 2:
            label_pos = (label_pos_tuple[0], label_pos_tuple[1])
            abbreviated_name = get_abbreviated_name(obj.name)
            
            # Calculate smart offset based on trajectory direction
            trajectory_idx = len(plot_azs) // 2  # Use middle point for direction calculation
            offset_x, offset_y = calculate_label_offset(label_pos[0], label_pos[1], trajectory_idx, plot_azs, alts)
            
            # Choose label background color based on scheduling status
            if is_scheduled:
                # Yellow transparent background for scheduled objects
                label_bg_color = "yellow"
                label_alpha = 0.6  # Slightly more opaque for better visibility of yellow
            else:
                # White transparent background for non-scheduled objects
                label_bg_color = "white"
                label_alpha = 0.4
            
            ax.annotate(abbreviated_name, 
                       label_pos,
                       xytext=(offset_x, offset_y),
                       textcoords='offset points',
                       color=plot_color,
                       fontweight='bold',
                       fontsize=8 if compact else 10,
                       bbox=dict(boxstyle="round,pad=0.2", facecolor=label_bg_color, alpha=label_alpha),
                       zorder=15)
            existing_positions.append(label_pos)

def plot_moon_trajectory(ax, start_time, end_time, use_margins=True, *, show_legend=True):
    """Plot moon trajectory and add it to the legend"""
    times = []
    alts = []
    azs = []
    hour_times = []
    hour_alts = []
    hour_azs = []
    
    start_time, end_time = local_to_utc(start_time), local_to_utc(end_time)
    hour_format = hour_marker_format(start_time, end_time)
    current_time = start_time
    while current_time < end_time:
        alt, az = calculate_moon_position(current_time)
        if is_visible(alt, az, use_margins=use_margins):
            times.append(current_time)
            alts.append(alt)
            azs.append(az)
            
            # Convert to local time for display
            local_time = utc_to_local(current_time)
            if local_time.minute == 0:
                hour_times.append(local_time)
                hour_alts.append(alt)
                hour_azs.append(az)
                
        current_time += timedelta(minutes=1)
    
    if azs:
        plot_azs = transform_azimuths_for_display(azs, MIN_AZ, MAX_AZ)
        plot_hour_azs = transform_azimuths_for_display(hour_azs, MIN_AZ, MAX_AZ)

        # Plot moon trajectory split around azimuth wrap boundaries
        for idx, (seg_az, seg_alt) in enumerate(split_trajectory_by_azimuth_wrap(plot_azs, alts, times=times)):
            ax.plot(seg_az, seg_alt, '-', color=MOON_TRAJECTORY_COLOR,
                   linewidth=MOON_LINE_WIDTH, label='Moon' if show_legend and idx == 0 else None, zorder=2)
        
        # Add hour markers
        for t, az, alt in zip(hour_times, plot_hour_azs, hour_alts):
            ax.plot(az, alt, 'o', color=MOON_MARKER_COLOR, 
                   markersize=MOON_MARKER_SIZE, zorder=3)
            ax.annotate(t.strftime(hour_format),
                       (az, alt),
                       xytext=(5, 5),
                       textcoords='offset points',
                       fontsize=8,
                       color=MOON_MARKER_COLOR,
                       zorder=3)

def plot_quarterly_trajectories(objects, start_time, end_time, schedule=None, use_margins=True):
    """Create 4-quarter trajectory plots to reduce visual clutter"""
    
    # Divide elapsed observing time, including on clock-change nights.
    start_time, end_time = local_to_utc(start_time), local_to_utc(end_time)
    total_duration = end_time - start_time
    quarter_duration = total_duration / 4
    
    quarters = {
        'Q1': (start_time, start_time + quarter_duration),
        'Q2': (start_time + quarter_duration, start_time + 2 * quarter_duration),
        'Q3': (start_time + 2 * quarter_duration, start_time + 3 * quarter_duration),
        'Q4': (start_time + 3 * quarter_duration, end_time)
    }
    
    # Count objects visible in each quarter
    quarter_objects = {'Q1': [], 'Q2': [], 'Q3': [], 'Q4': []}
    
    for obj in objects:
        periods = find_visibility_window(obj, utc_to_local(start_time), utc_to_local(end_time),
                                         use_margins=use_margins)
        for quarter_name, (q_start, q_end) in quarters.items():
            if any(local_to_utc(a) < q_end and local_to_utc(b) > q_start for a, b in periods):
                quarter_objects[quarter_name].append(obj)

    # Create 2x2 subplot with more space for cleaner look
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(2, 2, hspace=0.25, wspace=0.15)
    
    # Use the same date as the original for consistency
    night_date = utc_to_local(start_time).date()
    fig.suptitle(f'Object Trajectories by Night Quarter - {night_date}', fontsize=16, fontweight='bold')
    
    quarter_names = ['Q1', 'Q2', 'Q3', 'Q4']
    quarter_titles = [
        'First Quarter (Early Night)',
        'Second Quarter (Mid-Early Night)', 
        'Third Quarter (Mid-Late Night)',
        'Fourth Quarter (Late Night)'
    ]
    
    # Collect all unique objects across quarters for a single legend
    all_quarter_objects = set()
    has_moon_trajectory = False
    
    # Plot each quarter
    for i, (quarter_name, title) in enumerate(zip(quarter_names, quarter_titles)):
        row = i // 2
        col = i % 2
        ax = fig.add_subplot(gs[row, col])
        
        # Setup axis with wrap-safe azimuth window handling
        configure_azimuth_axis(ax, MIN_AZ, MAX_AZ, margin=10, use_cardinals=True)
        ax.set_ylim(MIN_ALT-10, MAX_ALT+10)
        ax.set_xlabel('Azimuth (degrees)')
        ax.set_ylabel('Altitude (degrees)')
        ax.grid(True, alpha=GRID_ALPHA)
        ax.set_title(title, fontweight='bold')
        
        # Add wrap-safe visible region segments (no labels to avoid legend entry)
        for seg_start, seg_end in get_visible_azimuth_segments(MIN_AZ, MAX_AZ):
            visible_region = Rectangle((seg_start, MIN_ALT),
                                     seg_end - seg_start,
                                     MAX_ALT - MIN_ALT,
                                     facecolor='green',
                                     alpha=VISIBLE_REGION_ALPHA)
            ax.add_patch(visible_region)
        
        # Get quarter time range and objects
        q_start, q_end = quarters[quarter_name]
        quarter_visible_objects = quarter_objects[quarter_name]
        
        # Check if moon is visible in this quarter
        moon_visible_in_quarter = False
        check_time = q_start
        while check_time <= q_end and not moon_visible_in_quarter:
            moon_alt, moon_az = calculate_moon_position(check_time)
            if is_visible(moon_alt, moon_az, use_margins=use_margins):
                moon_visible_in_quarter = True
                has_moon_trajectory = True
            check_time += timedelta(minutes=30)
        
        # Plot moon trajectory for this quarter (no legend)
        if moon_visible_in_quarter:
            plot_moon_trajectory_no_legend(ax, q_start, q_end, use_margins=use_margins)
        
        # Generate colors for this quarter's objects
        if quarter_visible_objects:
            # Use a better color distribution
            colormap = plt.get_cmap(COLOR_MAP)
            colors = colormap(np.linspace(0, 1, len(quarter_visible_objects)))
            
            # Plot trajectories for this quarter only (no legend)
            existing_positions = []
            for obj, color in zip(quarter_visible_objects, colors):
                plot_object_trajectory_no_legend(ax, obj, q_start, q_end, color, existing_positions, schedule, use_margins=use_margins)
                all_quarter_objects.add(obj.name)
        
        # Add quarter time info
        local_tz = get_local_timezone()
        q_start_local = q_start.astimezone(local_tz)
        q_end_local = q_end.astimezone(local_tz)
        time_text = f"{q_start_local:%H:%M %Z} - {q_end_local:%H:%M %Z}"
        ax.text(0.02, 0.98, time_text, transform=ax.transAxes, 
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.4),
                verticalalignment='top', fontsize=10, fontweight='bold')
        
        # Add object count
        obj_count_text = f"Objects: {len(quarter_visible_objects)}"
        ax.text(0.02, 0.02, obj_count_text, transform=ax.transAxes,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.9),
                verticalalignment='bottom', fontsize=10, fontweight='bold')
        
        # Add scheduled objects indicator if schedule provided
        if schedule:
            scheduled_in_quarter = []
            for sched_start, sched_end, sched_obj in schedule:
                # Check if schedule overlaps with this quarter
                if (local_to_utc(sched_start) < q_end and local_to_utc(sched_end) > q_start and
                    sched_obj in quarter_visible_objects):
                    scheduled_in_quarter.append(sched_obj.name)
            
            if scheduled_in_quarter:
                scheduled_text = f"Scheduled: {len(scheduled_in_quarter)}"
                ax.text(0.98, 0.02, scheduled_text, transform=ax.transAxes,
                        bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.9),
                        verticalalignment='bottom', horizontalalignment='right', 
                        fontsize=10, fontweight='bold')
    
    # Add a simple text summary instead of complex legends
    summary_text = (
        f"Total unique objects shown: {len(all_quarter_objects)}\n"
        f"Green area: Visible region"
    )
    if has_moon_trajectory:
        summary_text += " | Gold line: Moon trajectory"
    
    summary_text += "\nSolid lines: Sufficient time | Dashed lines: Insufficient time"
    
    # Add information about scheduled objects if any exist
    if schedule:
        summary_text += "\nYellow labels: Scheduled for observation"
    
    # Add summary as text in the figure (adjust position to avoid tight_layout issues)
    fig.text(0.02, 0.01, summary_text, fontsize=9, 
             bbox=dict(boxstyle="round,pad=0.4", facecolor="lightgray", alpha=0.9),
             verticalalignment='bottom')
    
    # Adjust layout manually instead of tight_layout to avoid warnings
    plt.subplots_adjust(left=0.08, right=0.98, top=0.93, bottom=0.12)
    return fig

def plot_moon_trajectory_no_legend(ax, start_time, end_time, use_margins=True):
    """Use the same lunar path and local time markers in detail views."""
    plot_moon_trajectory(ax, start_time, end_time, use_margins=use_margins,
                         show_legend=False)


def plot_object_trajectory_no_legend(ax, obj, start_time, end_time, color,
                                     existing_positions=None, schedule=None, use_margins=True):
    """Use the same visibility and moon checks in quarterly views."""
    plot_object_trajectory(ax, obj, start_time, end_time, color, existing_positions,
                           schedule, use_margins=use_margins, show_legend=False)
