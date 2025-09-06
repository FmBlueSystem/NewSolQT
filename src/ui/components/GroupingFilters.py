"""
Filter panel component for smart grouping interface.

Provides interactive filters and options for refining grouping results.
"""

import logging
from typing import Dict, Any, List

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QSpinBox, QCheckBox,
    QComboBox, QGroupBox, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

logger = logging.getLogger(__name__)


class GroupingFilters(QWidget):
    """
    Filter panel for grouping options.
    
    Provides various controls for filtering and configuring
    the grouping behavior.
    """
    
    # Signals
    filters_changed = pyqtSignal(dict)  # Emitted when any filter changes
    
    def __init__(self, parent=None):
        """Initialize the filters panel."""
        super().__init__(parent)
        
        self.filter_values = {}
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup the filter UI."""
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header = self._create_header()
        main_layout.addWidget(header)
        
        # Scroll area for filters
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("filtersScrollArea")
        
        # Filter container
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Add filter sections
        layout.addWidget(self._create_general_filters())
        layout.addWidget(self._create_mood_filters())
        layout.addWidget(self._create_temporal_filters())
        layout.addWidget(self._create_audio_filters())
        layout.addWidget(self._create_advanced_filters())
        
        layout.addStretch()
        
        scroll.setWidget(container)
        main_layout.addWidget(scroll)
        
        # Apply button
        apply_btn = QPushButton("Apply Filters")
        apply_btn.setObjectName("applyFiltersButton")
        apply_btn.clicked.connect(self._apply_filters)
        main_layout.addWidget(apply_btn)
    
    def _create_header(self) -> QWidget:
        """Create the filters header."""
        header = QFrame()
        header.setObjectName("filtersHeader")
        header.setFixedHeight(50)
        
        layout = QHBoxLayout(header)
        layout.setContentsMargins(15, 10, 15, 10)
        
        title = QLabel("Filters")
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Reset button
        reset_btn = QPushButton("Reset")
        reset_btn.setObjectName("resetButton")
        reset_btn.clicked.connect(self._reset_filters)
        layout.addWidget(reset_btn)
        
        return header
    
    def _create_general_filters(self) -> QGroupBox:
        """Create general filter options."""
        group = QGroupBox("General")
        layout = QVBoxLayout()
        
        # Min group size
        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel("Min Group Size:"))
        
        self.min_size_spin = QSpinBox()
        self.min_size_spin.setRange(1, 100)
        self.min_size_spin.setValue(3)
        self.min_size_spin.valueChanged.connect(
            lambda v: self._update_filter("min_group_size", v)
        )
        size_layout.addWidget(self.min_size_spin)
        
        layout.addLayout(size_layout)
        
        # Max groups
        max_layout = QHBoxLayout()
        max_layout.addWidget(QLabel("Max Groups:"))
        
        self.max_groups_spin = QSpinBox()
        self.max_groups_spin.setRange(5, 100)
        self.max_groups_spin.setValue(50)
        self.max_groups_spin.valueChanged.connect(
            lambda v: self._update_filter("max_groups", v)
        )
        max_layout.addWidget(self.max_groups_spin)
        
        layout.addLayout(max_layout)
        
        # Include uncategorized
        self.include_uncat_check = QCheckBox("Include Uncategorized")
        self.include_uncat_check.setChecked(True)
        self.include_uncat_check.stateChanged.connect(
            lambda s: self._update_filter("include_uncategorized", s == Qt.CheckState.Checked.value)
        )
        layout.addWidget(self.include_uncat_check)
        
        group.setLayout(layout)
        return group
    
    def _create_mood_filters(self) -> QGroupBox:
        """Create mood-specific filters."""
        group = QGroupBox("Mood Analysis")
        layout = QVBoxLayout()
        
        # Clustering method
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("Method:"))
        
        self.mood_method_combo = QComboBox()
        self.mood_method_combo.addItems(["Category", "K-Means", "Similarity"])
        self.mood_method_combo.currentTextChanged.connect(
            lambda t: self._update_filter("mood_clustering_method", t.lower().replace("-", ""))
        )
        method_layout.addWidget(self.mood_method_combo)
        
        layout.addLayout(method_layout)
        
        # Confidence threshold
        conf_layout = QHBoxLayout()
        conf_layout.addWidget(QLabel("Min Confidence:"))
        
        self.mood_conf_slider = QSlider(Qt.Orientation.Horizontal)
        self.mood_conf_slider.setRange(0, 100)
        self.mood_conf_slider.setValue(50)
        self.mood_conf_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.mood_conf_slider.setTickInterval(10)
        
        self.mood_conf_label = QLabel("50%")
        self.mood_conf_slider.valueChanged.connect(
            lambda v: (
                self.mood_conf_label.setText(f"{v}%"),
                self._update_filter("mood_min_confidence", v / 100.0)
            )
        )
        
        conf_layout.addWidget(self.mood_conf_slider)
        conf_layout.addWidget(self.mood_conf_label)
        
        layout.addLayout(conf_layout)
        
        group.setLayout(layout)
        return group
    
    def _create_temporal_filters(self) -> QGroupBox:
        """Create temporal/year filters."""
        group = QGroupBox("Temporal")
        layout = QVBoxLayout()
        
        # Year range mode
        year_layout = QHBoxLayout()
        year_layout.addWidget(QLabel("Year Grouping:"))
        
        self.year_mode_combo = QComboBox()
        self.year_mode_combo.addItems(["Year", "Decade", "Era", "Range"])
        self.year_mode_combo.currentTextChanged.connect(
            lambda t: self._update_filter("year_grouping_mode", t.lower())
        )
        year_layout.addWidget(self.year_mode_combo)
        
        layout.addLayout(year_layout)
        
        # Year range size
        range_layout = QHBoxLayout()
        range_layout.addWidget(QLabel("Range Size:"))
        
        self.year_range_spin = QSpinBox()
        self.year_range_spin.setRange(1, 50)
        self.year_range_spin.setValue(5)
        self.year_range_spin.setSuffix(" years")
        self.year_range_spin.valueChanged.connect(
            lambda v: self._update_filter("year_range", v)
        )
        range_layout.addWidget(self.year_range_spin)
        
        layout.addLayout(range_layout)
        
        group.setLayout(layout)
        return group
    
    def _create_audio_filters(self) -> QGroupBox:
        """Create audio property filters."""
        group = QGroupBox("Audio Properties")
        layout = QVBoxLayout()
        
        # Energy threshold
        energy_layout = QHBoxLayout()
        energy_layout.addWidget(QLabel("Energy Levels:"))
        
        self.energy_levels_spin = QSpinBox()
        self.energy_levels_spin.setRange(3, 10)
        self.energy_levels_spin.setValue(5)
        self.energy_levels_spin.valueChanged.connect(
            lambda v: self._update_filter("energy_num_levels", v)
        )
        energy_layout.addWidget(self.energy_levels_spin)
        
        layout.addLayout(energy_layout)
        
        # BPM ranges
        self.use_standard_bpm_check = QCheckBox("Use Standard BPM Ranges")
        self.use_standard_bpm_check.setChecked(True)
        self.use_standard_bpm_check.stateChanged.connect(
            lambda s: self._update_filter("use_standard_bpm", s == Qt.CheckState.Checked.value)
        )
        layout.addWidget(self.use_standard_bpm_check)
        
        # Acoustic properties
        acoustic_layout = QHBoxLayout()
        acoustic_layout.addWidget(QLabel("Property:"))
        
        self.acoustic_prop_combo = QComboBox()
        self.acoustic_prop_combo.addItems([
            "Combined", "Instrumentalness", "Speechiness",
            "Acousticness", "Liveness"
        ])
        self.acoustic_prop_combo.currentTextChanged.connect(
            lambda t: self._update_filter("acoustic_property_type", t.lower())
        )
        acoustic_layout.addWidget(self.acoustic_prop_combo)
        
        layout.addLayout(acoustic_layout)
        
        group.setLayout(layout)
        return group
    
    def _create_advanced_filters(self) -> QGroupBox:
        """Create advanced filter options."""
        group = QGroupBox("Advanced")
        layout = QVBoxLayout()
        
        # Merge similar genres
        self.merge_genres_check = QCheckBox("Merge Similar Genres")
        self.merge_genres_check.setChecked(True)
        self.merge_genres_check.stateChanged.connect(
            lambda s: self._update_filter("merge_similar_genres", s == Qt.CheckState.Checked.value)
        )
        layout.addWidget(self.merge_genres_check)
        
        # Include subtopics
        self.include_subtopics_check = QCheckBox("Include Lyrical Subtopics")
        self.include_subtopics_check.setChecked(False)
        self.include_subtopics_check.stateChanged.connect(
            lambda s: self._update_filter("include_subtopics", s == Qt.CheckState.Checked.value)
        )
        layout.addWidget(self.include_subtopics_check)
        
        # Sort order
        sort_layout = QHBoxLayout()
        sort_layout.addWidget(QLabel("Sort Order:"))
        
        self.sort_order_combo = QComboBox()
        self.sort_order_combo.addItems(["Descending", "Ascending"])
        self.sort_order_combo.currentTextChanged.connect(
            lambda t: self._update_filter("sort_order", "desc" if t == "Descending" else "asc")
        )
        sort_layout.addWidget(self.sort_order_combo)
        
        layout.addLayout(sort_layout)
        
        group.setLayout(layout)
        return group
    
    def _apply_styles(self):
        """Apply custom styles to the filters."""
        self.setStyleSheet("""
            QWidget {
                background-color: white;
            }
            
            #filtersHeader {
                background-color: #f5f5f5;
                border-bottom: 1px solid #ddd;
            }
            
            #filtersScrollArea {
                border: none;
                background-color: white;
            }
            
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            
            QSlider::groove:horizontal {
                height: 4px;
                background: #ddd;
                border-radius: 2px;
            }
            
            QSlider::handle:horizontal {
                background: #4CAF50;
                border: 1px solid #4CAF50;
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }
            
            QSlider::sub-page:horizontal {
                background: #4CAF50;
                border-radius: 2px;
            }
            
            #applyFiltersButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px;
                font-weight: bold;
            }
            
            #applyFiltersButton:hover {
                background-color: #45a049;
            }
            
            #resetButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 4px;
            }
            
            #resetButton:hover {
                background-color: #da190b;
            }
            
            QComboBox, QSpinBox {
                padding: 4px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            
            QCheckBox {
                spacing: 5px;
            }
            
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            
            QCheckBox::indicator:checked {
                background-color: #4CAF50;
                border: 1px solid #4CAF50;
                border-radius: 3px;
            }
        """)
    
    def _update_filter(self, key: str, value: Any):
        """Update a filter value."""
        self.filter_values[key] = value
        logger.debug(f"Filter updated: {key} = {value}")
    
    def _apply_filters(self):
        """Apply current filter settings."""
        self.filters_changed.emit(self.filter_values)
        logger.info(f"Filters applied: {self.filter_values}")
    
    def _reset_filters(self):
        """Reset all filters to default values."""
        # Reset UI controls
        self.min_size_spin.setValue(3)
        self.max_groups_spin.setValue(50)
        self.include_uncat_check.setChecked(True)
        self.mood_method_combo.setCurrentIndex(0)
        self.mood_conf_slider.setValue(50)
        self.year_mode_combo.setCurrentIndex(0)
        self.year_range_spin.setValue(5)
        self.energy_levels_spin.setValue(5)
        self.use_standard_bpm_check.setChecked(True)
        self.acoustic_prop_combo.setCurrentIndex(0)
        self.merge_genres_check.setChecked(True)
        self.include_subtopics_check.setChecked(False)
        self.sort_order_combo.setCurrentIndex(0)
        
        # Clear filter values
        self.filter_values.clear()
        
        # Emit change signal
        self.filters_changed.emit(self.filter_values)
        logger.info("Filters reset to defaults")
    
    def get_filter_options(self) -> Dict[str, Any]:
        """Get current filter options."""
        return self.filter_values.copy()
    
    def set_filter_options(self, options: Dict[str, Any]):
        """Set filter options programmatically."""
        self.filter_values = options.copy()
        # TODO: Update UI controls to match
        self.filters_changed.emit(self.filter_values)