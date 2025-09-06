"""
Main view component for intelligent music grouping interface.

Provides the primary UI for browsing and interacting with grouped music collections.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QPushButton, QComboBox, QSpinBox,
    QGridLayout, QFrame, QSplitter, QStackedWidget,
    QProgressBar, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QIcon, QPalette

from .GroupCard import GroupCard
from .GroupingFilters import GroupingFilters
from ...core.grouping import GroupingEngine, GroupingConfig
from ...core.grouping.grouping_engine import GroupingType

logger = logging.getLogger(__name__)


class GroupingWorker(QThread):
    """Background worker for grouping operations."""
    
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    progress = pyqtSignal(int, str)
    
    def __init__(self, engine: GroupingEngine, tracks: List[Dict], 
                 grouping_type: GroupingType, options: Dict):
        super().__init__()
        self.engine = engine
        self.tracks = tracks
        self.grouping_type = grouping_type
        self.options = options
    
    def run(self):
        """Execute grouping in background."""
        try:
            self.progress.emit(10, "Preparing tracks...")
            
            self.progress.emit(30, f"Applying {self.grouping_type.value} grouping...")
            result = self.engine.group(self.tracks, self.grouping_type, self.options)
            
            self.progress.emit(90, "Finalizing results...")
            self.finished.emit(result.to_dict())
            
        except Exception as e:
            logger.error(f"Grouping failed: {e}")
            self.error.emit(str(e))


class GroupingView(QWidget):
    """
    Main view for smart grouping interface.
    
    Displays grouped music collections with filtering, sorting,
    and interactive exploration capabilities.
    """
    
    # Signals
    track_selected = pyqtSignal(dict)  # Emitted when a track is selected
    group_selected = pyqtSignal(dict)  # Emitted when a group is selected
    
    def __init__(self, parent=None):
        """Initialize the grouping view."""
        super().__init__(parent)
        
        # Initialize grouping engine
        self.engine = self._create_engine()
        self.current_groups = []
        self.current_tracks = []
        self.worker = None
        
        # Setup UI
        self._setup_ui()
        self._apply_styles()
        
        # Load initial data
        QTimer.singleShot(100, self._load_initial_data)
    
    def _create_engine(self) -> GroupingEngine:
        """Create and configure the grouping engine."""
        config = GroupingConfig(
            max_items=10000,
            cache_enabled=True,
            cache_ttl=3600
        )
        return GroupingEngine(config)
    
    def _setup_ui(self):
        """Setup the user interface."""
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header = self._create_header()
        layout.addWidget(header)
        
        # Main content area
        content = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - Filters
        self.filters = GroupingFilters()
        self.filters.filters_changed.connect(self._on_filters_changed)
        content.addWidget(self.filters)
        
        # Right panel - Groups display
        groups_widget = self._create_groups_widget()
        content.addWidget(groups_widget)
        
        # Set splitter sizes (20% filters, 80% content)
        content.setSizes([200, 800])
        
        layout.addWidget(content)
        
        # Status bar
        self.status_bar = self._create_status_bar()
        layout.addWidget(self.status_bar)
    
    def _create_header(self) -> QWidget:
        """Create the header section."""
        header = QFrame()
        header.setObjectName("groupingHeader")
        header.setFixedHeight(80)
        
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 10, 20, 10)
        
        # Title
        title = QLabel("Smart Grouping")
        title.setObjectName("groupingTitle")
        font = QFont()
        font.setPointSize(24)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Grouping type selector
        type_label = QLabel("Group by:")
        layout.addWidget(type_label)
        
        self.type_selector = QComboBox()
        self.type_selector.setMinimumWidth(150)
        strategies = self.engine.get_available_strategies()
        for strategy in strategies:
            self.type_selector.addItem(
                strategy["name"],
                strategy["type"]
            )
        self.type_selector.currentIndexChanged.connect(self._on_grouping_type_changed)
        layout.addWidget(self.type_selector)
        
        # Refresh button
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("refreshButton")
        self.refresh_btn.clicked.connect(self._refresh_grouping)
        layout.addWidget(self.refresh_btn)
        
        # Settings button
        settings_btn = QPushButton("⚙")
        settings_btn.setObjectName("settingsButton")
        settings_btn.setFixedSize(40, 40)
        settings_btn.clicked.connect(self._show_settings)
        layout.addWidget(settings_btn)
        
        return header
    
    def _create_groups_widget(self) -> QWidget:
        """Create the groups display widget."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # View mode selector
        view_bar = QHBoxLayout()
        
        view_label = QLabel("View:")
        view_bar.addWidget(view_label)
        
        self.view_mode = QComboBox()
        self.view_mode.addItems(["Cards", "List", "Compact"])
        self.view_mode.currentTextChanged.connect(self._on_view_mode_changed)
        view_bar.addWidget(self.view_mode)
        
        view_bar.addStretch()
        
        # Sort options
        sort_label = QLabel("Sort:")
        view_bar.addWidget(sort_label)
        
        self.sort_selector = QComboBox()
        self.sort_selector.addItems(["Track Count", "Name", "Date Added"])
        self.sort_selector.currentTextChanged.connect(self._sort_groups)
        view_bar.addWidget(self.sort_selector)
        
        layout.addLayout(view_bar)
        
        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Scroll area for groups
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("groupsScrollArea")
        
        # Groups container
        self.groups_container = QWidget()
        self.groups_layout = QGridLayout(self.groups_container)
        self.groups_layout.setSpacing(15)
        
        scroll.setWidget(self.groups_container)
        layout.addWidget(scroll)
        
        return widget
    
    def _create_status_bar(self) -> QWidget:
        """Create the status bar."""
        status = QFrame()
        status.setObjectName("statusBar")
        status.setFixedHeight(30)
        
        layout = QHBoxLayout(status)
        layout.setContentsMargins(10, 0, 10, 0)
        
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        self.stats_label = QLabel("")
        layout.addWidget(self.stats_label)
        
        return status
    
    def _apply_styles(self):
        """Apply custom styles to the view."""
        self.setStyleSheet("""
            #groupingHeader {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2a2a2a, stop:1 #1a1a1a);
                border-bottom: 1px solid #333;
            }
            
            #groupingTitle {
                color: #fff;
            }
            
            #refreshButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            
            #refreshButton:hover {
                background-color: #45a049;
            }
            
            #settingsButton {
                background-color: #555;
                color: white;
                border: none;
                border-radius: 20px;
                font-size: 18px;
            }
            
            #settingsButton:hover {
                background-color: #666;
            }
            
            #groupsScrollArea {
                background-color: #f5f5f5;
                border: none;
            }
            
            #statusBar {
                background-color: #2a2a2a;
                color: #ccc;
            }
            
            QComboBox {
                padding: 5px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
            }
            
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 4px;
                text-align: center;
            }
            
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
        """)
    
    def _load_initial_data(self):
        """Load initial track data."""
        self.status_label.setText("Loading tracks...")
        
        # In a real implementation, this would load from the database
        # For now, create some dummy data
        self.current_tracks = self._get_dummy_tracks()
        
        # Perform initial grouping
        self._refresh_grouping()
    
    def _get_dummy_tracks(self) -> List[Dict[str, Any]]:
        """Get dummy track data for testing."""
        # This would be replaced with actual database queries
        tracks = []
        genres = ["Electronic", "Rock", "Pop", "Jazz", "Classical"]
        moods = ["Happy", "Sad", "Energetic", "Calm", "Mysterious"]
        years = list(range(2010, 2024))
        
        for i in range(100):
            tracks.append({
                "id": f"track_{i}",
                "title": f"Track {i}",
                "artist": f"Artist {i % 20}",
                "genre": genres[i % len(genres)],
                "mood": moods[i % len(moods)],
                "year": years[i % len(years)],
                "bpm": 60 + (i * 2) % 140,
                "energy": (i % 100) / 100.0,
                "key": f"{['C', 'D', 'E', 'F', 'G', 'A', 'B'][i % 7]}"
            })
        
        return tracks
    
    def _refresh_grouping(self):
        """Refresh the current grouping."""
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Busy", "A grouping operation is already in progress.")
            return
        
        # Get selected grouping type
        grouping_type_str = self.type_selector.currentData()
        if not grouping_type_str:
            return
        
        try:
            grouping_type = GroupingType(grouping_type_str)
        except ValueError:
            logger.error(f"Invalid grouping type: {grouping_type_str}")
            return
        
        # Get filter options
        options = self.filters.get_filter_options()
        
        # Show progress
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.refresh_btn.setEnabled(False)
        
        # Start worker thread
        self.worker = GroupingWorker(
            self.engine,
            self.current_tracks,
            grouping_type,
            options
        )
        
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_grouping_complete)
        self.worker.error.connect(self._on_grouping_error)
        
        self.worker.start()
    
    def _on_progress(self, value: int, message: str):
        """Handle progress updates."""
        self.progress_bar.setValue(value)
        self.status_label.setText(message)
    
    def _on_grouping_complete(self, result: Dict[str, Any]):
        """Handle grouping completion."""
        self.progress_bar.setVisible(False)
        self.refresh_btn.setEnabled(True)
        
        # Update groups
        self.current_groups = result.get("groups", [])
        self._display_groups()
        
        # Update status
        total_groups = len(self.current_groups)
        total_tracks = sum(len(g.get("tracks", [])) for g in self.current_groups)
        self.status_label.setText("Grouping complete")
        self.stats_label.setText(f"{total_groups} groups, {total_tracks} tracks")
    
    def _on_grouping_error(self, error: str):
        """Handle grouping errors."""
        self.progress_bar.setVisible(False)
        self.refresh_btn.setEnabled(True)
        
        self.status_label.setText("Grouping failed")
        QMessageBox.critical(self, "Grouping Error", f"Failed to group tracks: {error}")
    
    def _display_groups(self):
        """Display the grouped tracks."""
        # Clear existing groups
        while self.groups_layout.count():
            item = self.groups_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Add new groups
        view_mode = self.view_mode.currentText()
        
        if view_mode == "Cards":
            cols = 3
            for i, group in enumerate(self.current_groups):
                card = GroupCard(group)
                card.clicked.connect(lambda g=group: self._on_group_clicked(g))
                row = i // cols
                col = i % cols
                self.groups_layout.addWidget(card, row, col)
        
        elif view_mode == "List":
            for i, group in enumerate(self.current_groups):
                card = GroupCard(group, compact=False)
                card.clicked.connect(lambda g=group: self._on_group_clicked(g))
                self.groups_layout.addWidget(card, i, 0)
        
        else:  # Compact
            cols = 4
            for i, group in enumerate(self.current_groups):
                card = GroupCard(group, compact=True)
                card.clicked.connect(lambda g=group: self._on_group_clicked(g))
                row = i // cols
                col = i % cols
                self.groups_layout.addWidget(card, row, col)
    
    def _on_group_clicked(self, group: Dict[str, Any]):
        """Handle group selection."""
        self.group_selected.emit(group)
        logger.info(f"Group selected: {group.get('name')}")
    
    def _on_grouping_type_changed(self, index: int):
        """Handle grouping type change."""
        self._refresh_grouping()
    
    def _on_view_mode_changed(self, mode: str):
        """Handle view mode change."""
        self._display_groups()
    
    def _on_filters_changed(self, filters: Dict[str, Any]):
        """Handle filter changes."""
        # Apply filters and refresh
        self._refresh_grouping()
    
    def _sort_groups(self):
        """Sort the displayed groups."""
        sort_by = self.sort_selector.currentText()
        
        if sort_by == "Track Count":
            self.current_groups.sort(key=lambda g: len(g.get("tracks", [])), reverse=True)
        elif sort_by == "Name":
            self.current_groups.sort(key=lambda g: g.get("name", ""))
        elif sort_by == "Date Added":
            self.current_groups.sort(key=lambda g: g.get("created_at", ""), reverse=True)
        
        self._display_groups()
    
    def _show_settings(self):
        """Show grouping settings dialog."""
        QMessageBox.information(self, "Settings", "Grouping settings dialog would appear here")
    
    def get_current_groups(self) -> List[Dict[str, Any]]:
        """Get the currently displayed groups."""
        return self.current_groups
    
    def set_tracks(self, tracks: List[Dict[str, Any]]):
        """Set the tracks to be grouped."""
        self.current_tracks = tracks
        self._refresh_grouping()