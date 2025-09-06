"""
Card component for displaying a music group.

Provides an interactive card UI for showing grouped tracks with
visual appeal and quick actions.
"""

import logging
from typing import Dict, Any, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QRect, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QPalette, QPixmap, QPainter, QBrush, QLinearGradient

logger = logging.getLogger(__name__)


class GroupCard(QFrame):
    """
    Card widget for displaying a group of tracks.
    
    Shows group information with cover art, statistics,
    and interactive elements.
    """
    
    # Signals
    clicked = pyqtSignal(dict)  # Emitted when card is clicked
    play_clicked = pyqtSignal(dict)  # Emitted when play button is clicked
    
    def __init__(self, group_data: Dict[str, Any], compact: bool = False, parent=None):
        """
        Initialize the group card.
        
        Args:
            group_data: Dictionary containing group information
            compact: Whether to use compact display mode
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.group_data = group_data
        self.compact = compact
        self.is_hovered = False
        
        self._setup_ui()
        self._apply_styles()
        self._load_data()
        
        # Enable mouse tracking for hover effects
        self.setMouseTracking(True)
    
    def _setup_ui(self):
        """Setup the card UI."""
        self.setFrameStyle(QFrame.Shape.Box)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Set size based on mode
        if self.compact:
            self.setFixedSize(180, 220)
        else:
            self.setFixedSize(280, 320)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Cover art / Visual representation
        self.cover_widget = self._create_cover_widget()
        layout.addWidget(self.cover_widget)
        
        # Group name
        self.name_label = QLabel()
        self.name_label.setWordWrap(True)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(14 if not self.compact else 12)
        font.setBold(True)
        self.name_label.setFont(font)
        layout.addWidget(self.name_label)
        
        # Description (not in compact mode)
        if not self.compact:
            self.desc_label = QLabel()
            self.desc_label.setWordWrap(True)
            self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.desc_label.setStyleSheet("color: #666;")
            layout.addWidget(self.desc_label)
        
        # Statistics
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(4)
        
        self.track_count_label = QLabel()
        self.track_count_label.setStyleSheet("color: #888; font-size: 11px;")
        stats_layout.addWidget(self.track_count_label)
        
        stats_layout.addStretch()
        
        # Play button
        self.play_btn = QPushButton("▶")
        self.play_btn.setFixedSize(30, 30)
        self.play_btn.setObjectName("playButton")
        self.play_btn.clicked.connect(self._on_play_clicked)
        stats_layout.addWidget(self.play_btn)
        
        layout.addLayout(stats_layout)
        
        # Add drop shadow effect
        self._add_shadow()
    
    def _create_cover_widget(self) -> QWidget:
        """Create the cover art widget."""
        cover = QLabel()
        cover.setObjectName("groupCover")
        
        if self.compact:
            cover.setFixedSize(156, 100)
        else:
            cover.setFixedSize(256, 160)
        
        cover.setScaledContents(True)
        cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Create a gradient placeholder
        self._set_gradient_cover(cover)
        
        return cover
    
    def _set_gradient_cover(self, label: QLabel):
        """Set a gradient background as cover art."""
        width = label.width()
        height = label.height()
        
        pixmap = QPixmap(width, height)
        painter = QPainter(pixmap)
        
        # Create gradient based on group type
        gradient = QLinearGradient(0, 0, width, height)
        
        # Choose colors based on group name or type
        group_name = self.group_data.get("name", "").lower()
        
        if "energy" in group_name or "high" in group_name:
            gradient.setColorAt(0, QColor("#FF6B6B"))
            gradient.setColorAt(1, QColor("#4ECDC4"))
        elif "calm" in group_name or "low" in group_name:
            gradient.setColorAt(0, QColor("#667EEA"))
            gradient.setColorAt(1, QColor("#764BA2"))
        elif "mood" in group_name:
            gradient.setColorAt(0, QColor("#F093FB"))
            gradient.setColorAt(1, QColor("#F5576C"))
        elif "year" in group_name or "decade" in group_name:
            gradient.setColorAt(0, QColor("#FA709A"))
            gradient.setColorAt(1, QColor("#FEE140"))
        elif "genre" in group_name:
            gradient.setColorAt(0, QColor("#30CFD0"))
            gradient.setColorAt(1, QColor("#330867"))
        else:
            gradient.setColorAt(0, QColor("#667EEA"))
            gradient.setColorAt(1, QColor("#764BA2"))
        
        painter.fillRect(0, 0, width, height, QBrush(gradient))
        
        # Add text overlay
        painter.setPen(QColor(255, 255, 255, 200))
        font = QFont()
        font.setPointSize(24 if not self.compact else 18)
        font.setBold(True)
        painter.setFont(font)
        
        # Draw group initial or icon
        group_name = self.group_data.get("name", "?")
        if group_name:
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, group_name[0].upper())
        
        painter.end()
        label.setPixmap(pixmap)
    
    def _add_shadow(self):
        """Add drop shadow effect to the card."""
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 2)
        self.setGraphicsEffect(shadow)
    
    def _apply_styles(self):
        """Apply custom styles to the card."""
        self.setStyleSheet(f"""
            GroupCard {{
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }}
            
            GroupCard:hover {{
                border: 1px solid #4CAF50;
                background-color: #fafafa;
            }}
            
            #playButton {{
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 15px;
                font-size: 14px;
            }}
            
            #playButton:hover {{
                background-color: #45a049;
            }}
            
            #groupCover {{
                border-radius: 4px;
            }}
        """)
    
    def _load_data(self):
        """Load group data into the UI."""
        # Set name
        name = self.group_data.get("name", "Unknown Group")
        self.name_label.setText(name)
        
        # Set description if available and not compact
        if not self.compact and "description" in self.group_data:
            desc = self.group_data["description"]
            if len(desc) > 50:
                desc = desc[:47] + "..."
            self.desc_label.setText(desc)
        
        # Set track count
        track_count = self.group_data.get("track_count", len(self.group_data.get("tracks", [])))
        self.track_count_label.setText(f"{track_count} tracks")
    
    def mousePressEvent(self, event):
        """Handle mouse press events."""
        if event.button() == Qt.MouseButton.LeftButton:
            # Check if play button was clicked
            play_btn_rect = self.play_btn.geometry()
            if not play_btn_rect.contains(event.pos()):
                self.clicked.emit(self.group_data)
        
        super().mousePressEvent(event)
    
    def enterEvent(self, event):
        """Handle mouse enter events."""
        self.is_hovered = True
        self._animate_hover(True)
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Handle mouse leave events."""
        self.is_hovered = False
        self._animate_hover(False)
        super().leaveEvent(event)
    
    def _animate_hover(self, hover: bool):
        """Animate card on hover."""
        # Create animation for shadow
        if hover:
            shadow = self.graphicsEffect()
            if isinstance(shadow, QGraphicsDropShadowEffect):
                shadow.setBlurRadius(20)
                shadow.setOffset(0, 4)
        else:
            shadow = self.graphicsEffect()
            if isinstance(shadow, QGraphicsDropShadowEffect):
                shadow.setBlurRadius(15)
                shadow.setOffset(0, 2)
    
    def _on_play_clicked(self):
        """Handle play button click."""
        self.play_clicked.emit(self.group_data)
        logger.info(f"Play clicked for group: {self.group_data.get('name')}")
    
    def get_group_data(self) -> Dict[str, Any]:
        """Get the group data."""
        return self.group_data
    
    def update_data(self, group_data: Dict[str, Any]):
        """Update the group data and refresh display."""
        self.group_data = group_data
        self._load_data()
        self._set_gradient_cover(self.cover_widget)