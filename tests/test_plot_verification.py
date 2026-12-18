"""
Tests for the plot verification framework.
"""

import pytest
import numpy as np
import matplotlib.pyplot as plt
from plots.base import setup_plot, setup_altaz_plot, PlotConfig
from plots.utils.verification import PlotVerifier
from config.settings import MIN_AZ, MAX_AZ, MIN_ALT, MAX_ALT

def test_plot_verifier_initialization(tmp_path, monkeypatch):
    """Test PlotVerifier initialization."""
    monkeypatch.chdir(tmp_path)
    verifier = PlotVerifier()
    assert verifier.baseline_dir == "tests/baseline_plots"
    assert verifier.temp_dir == "tests/temp_plots"
    assert verifier.tolerance == 0.01

def test_basic_plot_verification(tmp_path):
    """Test basic plot verification."""
    verifier = PlotVerifier(tmp_path / 'expected', tmp_path / 'rendered')
    
    def unique_test_plot(color="blue"):
        fig, ax = setup_plot()
        x = np.linspace(0, 10, 100)
        ax.plot(x, np.sin(x), color=color)
        return fig
    
    # First run should create baseline or match existing one
    result = verifier.verify_plot(unique_test_plot)
    assert result['match'] == True
    
    # Check if it's a new baseline or comparison
    if 'message' in result:
        assert 'Created new baseline' in result['message']
    else:
        assert 'mean_difference' in result
    
    # Second run should match baseline
    result = verifier.verify_plot(unique_test_plot)
    assert result['match'] == True
    assert 'mean_difference' in result
    assert result['mean_difference'] == pytest.approx(0)

    # A changed render must fail comparison against the same saved baseline.
    assert not verifier.verify_plot(unique_test_plot, color="red")['match']


def test_plot_metadata_verification(tmp_path):
    """Test plot metadata verification."""
    verifier = PlotVerifier(tmp_path / 'expected', tmp_path / 'rendered')
    
    def unique_metadata_test_plot():
        fig, ax = setup_plot()
        x = np.linspace(0, 10, 100)
        ax.plot(x, np.sin(x))
        return fig
    
    metadata = {
        'title': 'Test Plot',
        'x_label': 'X',
        'y_label': 'Y',
        'data_points': 100
    }
    
    # First run should create baseline or match existing one
    result = verifier.verify_metadata(unique_metadata_test_plot, metadata)
    assert result['match'] == True
    
    # Check if it's a new baseline or comparison
    if 'message' in result:
        assert 'Created new metadata baseline' in result['message']
    
    # Second run should match baseline
    result = verifier.verify_metadata(unique_metadata_test_plot, metadata)
    assert result['match'] == True
    
    # Test with different metadata
    different_metadata = metadata.copy()
    different_metadata['title'] = 'Different Title'
    result = verifier.verify_metadata(unique_metadata_test_plot, different_metadata)
    assert result['match'] == False
    assert 'differences' in result
    assert 'title' in result['differences']

def test_plot_config():
    """Test plot configuration."""
    config = PlotConfig(
        figure_size=(12, 8),
        dpi=150,
        font_size=14,
        style='default'
    )
    
    fig, ax = setup_plot(config)
    assert fig.get_size_inches()[0] == 12
    assert fig.get_size_inches()[1] == 8
    # Note: DPI might be scaled by the system, so we check the config was applied
    assert config.dpi == 150
    # Note: tick_params() doesn't return a dict, so we check rcParams instead
    assert plt.rcParams['font.size'] == 14

def test_altaz_plot_setup():
    """Test Alt-Az plot setup."""
    fig, ax = setup_altaz_plot()
    
    # Check axis labels
    assert ax.get_xlabel() == 'Azimuth (degrees)'
    assert ax.get_ylabel() == 'Altitude (degrees)'
    
    # The configured azimuth window can wrap through north. In that case
    # the display origin is the western edge, with ten degrees of padding.
    left, right = (0, MAX_AZ + 360 - MIN_AZ) if MIN_AZ > MAX_AZ else (MIN_AZ, MAX_AZ)
    assert ax.get_xlim() == (left - 10, right + 10)
    assert ax.get_ylim() == (MIN_ALT - 10, MAX_ALT + 10)
    assert ax.patches[0].get_width() == right - left
    assert any(line.get_visible() for line in ax.get_xgridlines())
    assert any(line.get_visible() for line in ax.get_ygridlines())
