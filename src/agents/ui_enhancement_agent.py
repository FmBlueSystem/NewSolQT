"""
UI Enhancement Agent - Advanced UI improvements and animations
Handles responsive design, smooth animations, and user experience optimizations
"""

from PyQt6.QtCore import (
    QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
    QSequentialAnimationGroup, QTimer, pyqtSignal, QObject,
    QPoint, QRect, QSize, Qt, QThread
)
from PyQt6.QtWidgets import (
    QWidget, QGraphicsDropShadowEffect, QLabel,
    QPushButton, QFrame, QVBoxLayout, QHBoxLayout,
    QGridLayout, QStackedWidget, QScrollArea
)
from PyQt6.QtGui import (
    QPainter, QPainterPath, QLinearGradient,
    QRadialGradient, QColor, QFont, QPixmap,
    QPalette, QBrush, QPen
)
import logging
from typing import List, Optional, Dict, Any, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AnimationConfig:
    """Animation configuration"""
    duration: int = 300
    easing: QEasingCurve.Type = QEasingCurve.Type.InOutCubic
    delay: int = 0
    loop: bool = False


class UIEnhancementAgent(QObject):
    """
    Advanced UI enhancement agent with animations and effects
    """
    
    # Signals
    animation_started = pyqtSignal(str)
    animation_finished = pyqtSignal(str)
    theme_changed = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.animations = {}
        self.effects = {}
        self.themes = self._initialize_themes()
        self.current_theme = 'dark'
        
    def _initialize_themes(self) -> Dict[str, Dict[str, Any]]:
        """Initialize color themes"""
        return {
            'dark': {
                'background': '#0A0A0A',
                'surface': '#1A1A1A',
                'primary': '#00D4FF',
                'secondary': '#FF00FF',
                'text': '#FFFFFF',
                'text_secondary': '#B0B0B0',
                'accent': '#00FF88',
                'error': '#FF3366',
                'success': '#00FF88',
                'warning': '#FFD700'
            },
            'light': {
                'background': '#FFFFFF',
                'surface': '#F5F5F5',
                'primary': '#0080FF',
                'secondary': '#FF00FF',
                'text': '#000000',
                'text_secondary': '#666666',
                'accent': '#00CC66',
                'error': '#FF0044',
                'success': '#00CC66',
                'warning': '#FFA500'
            },
            'neon': {
                'background': '#000000',
                'surface': '#0A0A0A',
                'primary': '#00FFFF',
                'secondary': '#FF00FF',
                'text': '#FFFFFF',
                'text_secondary': '#00FFFF',
                'accent': '#FFFF00',
                'error': '#FF0066',
                'success': '#00FF00',
                'warning': '#FFAA00'
            }
        }
    
    def animate_fade_in(self, widget: QWidget, config: Optional[AnimationConfig] = None):
        """Fade in animation"""
        if not config:
            config = AnimationConfig()
        
        widget.setWindowOpacity(0)
        animation = QPropertyAnimation(widget, b"windowOpacity")
        animation.setDuration(config.duration)
        animation.setStartValue(0)
        animation.setEndValue(1)
        animation.setEasingCurve(config.easing)
        
        if config.delay:
            QTimer.singleShot(config.delay, animation.start)
        else:
            animation.start()
        
        self.animations[widget] = animation
        return animation
    
    def animate_slide(self, widget: QWidget, start: QPoint, end: QPoint,
                     config: Optional[AnimationConfig] = None):
        """Slide animation"""
        if not config:
            config = AnimationConfig()
        
        animation = QPropertyAnimation(widget, b"pos")
        animation.setDuration(config.duration)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.setEasingCurve(config.easing)
        
        if config.delay:
            QTimer.singleShot(config.delay, animation.start)
        else:
            animation.start()
        
        self.animations[widget] = animation
        return animation
    
    def animate_scale(self, widget: QWidget, start_size: QSize, end_size: QSize,
                     config: Optional[AnimationConfig] = None):
        """Scale animation"""
        if not config:
            config = AnimationConfig()
        
        animation = QPropertyAnimation(widget, b"size")
        animation.setDuration(config.duration)
        animation.setStartValue(start_size)
        animation.setEndValue(end_size)
        animation.setEasingCurve(config.easing)
        
        if config.delay:
            QTimer.singleShot(config.delay, animation.start)
        else:
            animation.start()
        
        self.animations[widget] = animation
        return animation
    
    def animate_color(self, widget: QWidget, start_color: QColor, end_color: QColor,
                     config: Optional[AnimationConfig] = None):
        """Color transition animation"""
        if not config:
            config = AnimationConfig()
        
        animation = QPropertyAnimation(widget, b"styleSheet")
        animation.setDuration(config.duration)
        
        start_style = f"background-color: {start_color.name()};"
        end_style = f"background-color: {end_color.name()};"
        
        animation.setStartValue(start_style)
        animation.setEndValue(end_style)
        animation.setEasingCurve(config.easing)
        
        if config.delay:
            QTimer.singleShot(config.delay, animation.start)
        else:
            animation.start()
        
        self.animations[widget] = animation
        return animation
    
    def create_ripple_effect(self, widget: QWidget, pos: QPoint):
        """Create material design ripple effect"""
        ripple = QLabel(widget)
        ripple.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.3);
            border-radius: 50%;
        """)
        ripple.resize(0, 0)
        ripple.move(pos)
        ripple.show()
        
        # Animate ripple
        animation = QPropertyAnimation(ripple, b"size")
        animation.setDuration(500)
        animation.setStartValue(QSize(0, 0))
        animation.setEndValue(QSize(200, 200))
        animation.setEasingCurve(QEasingCurve.Type.OutQuad)
        
        # Fade out
        opacity_animation = QPropertyAnimation(ripple, b"windowOpacity")
        opacity_animation.setDuration(500)
        opacity_animation.setStartValue(0.3)
        opacity_animation.setEndValue(0)
        
        # Group animations
        group = QParallelAnimationGroup()
        group.addAnimation(animation)
        group.addAnimation(opacity_animation)
        
        # Clean up after animation
        group.finished.connect(ripple.deleteLater)
        
        group.start()
    
    def add_shadow_effect(self, widget: QWidget, blur: int = 20,
                         offset: QPoint = QPoint(0, 5),
                         color: QColor = QColor(0, 0, 0, 100)):
        """Add drop shadow effect to widget"""
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur)
        shadow.setOffset(offset)
        shadow.setColor(color)
        widget.setGraphicsEffect(shadow)
        self.effects[widget] = shadow
        return shadow
    
    def create_gradient_background(self, widget: QWidget, colors: List[QColor],
                                  direction: str = 'vertical'):
        """Create gradient background for widget"""
        gradient = QLinearGradient()
        
        if direction == 'vertical':
            gradient.setStart(0, 0)
            gradient.setFinalStop(0, widget.height())
        elif direction == 'horizontal':
            gradient.setStart(0, 0)
            gradient.setFinalStop(widget.width(), 0)
        elif direction == 'diagonal':
            gradient.setStart(0, 0)
            gradient.setFinalStop(widget.width(), widget.height())
        
        # Add color stops
        for i, color in enumerate(colors):
            position = i / (len(colors) - 1) if len(colors) > 1 else 0
            gradient.setColorAt(position, color)
        
        # Apply gradient
        palette = widget.palette()
        palette.setBrush(QPalette.ColorRole.Window, QBrush(gradient))
        widget.setPalette(palette)
        widget.setAutoFillBackground(True)
    
    def create_glass_effect(self, widget: QWidget):
        """Create glassmorphism effect"""
        widget.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 10px;
            backdrop-filter: blur(10px);
        """)
        self.add_shadow_effect(widget, blur=30, color=QColor(0, 0, 0, 50))
    
    def create_neumorphic_effect(self, widget: QWidget, theme: str = 'light'):
        """Create neumorphism effect"""
        if theme == 'light':
            widget.setStyleSheet("""
                background: #e0e0e0;
                border-radius: 10px;
                box-shadow: 5px 5px 10px #bebebe,
                           -5px -5px 10px #ffffff;
            """)
        else:
            widget.setStyleSheet("""
                background: #2a2a2a;
                border-radius: 10px;
                box-shadow: 5px 5px 10px #1a1a1a,
                           -5px -5px 10px #3a3a3a;
            """)
    
    def create_pulse_animation(self, widget: QWidget, config: Optional[AnimationConfig] = None):
        """Create pulsing animation"""
        if not config:
            config = AnimationConfig(duration=1000, loop=True)
        
        # Scale up
        scale_up = QPropertyAnimation(widget, b"size")
        scale_up.setDuration(config.duration // 2)
        scale_up.setStartValue(widget.size())
        scale_up.setEndValue(QSize(
            int(widget.width() * 1.1),
            int(widget.height() * 1.1)
        ))
        scale_up.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        # Scale down
        scale_down = QPropertyAnimation(widget, b"size")
        scale_down.setDuration(config.duration // 2)
        scale_down.setStartValue(QSize(
            int(widget.width() * 1.1),
            int(widget.height() * 1.1)
        ))
        scale_down.setEndValue(widget.size())
        scale_down.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        # Sequence
        sequence = QSequentialAnimationGroup()
        sequence.addAnimation(scale_up)
        sequence.addAnimation(scale_down)
        
        if config.loop:
            sequence.setLoopCount(-1)  # Infinite loop
        
        sequence.start()
        self.animations[widget] = sequence
        return sequence
    
    def create_loading_spinner(self, parent: QWidget, size: int = 50) -> QWidget:
        """Create animated loading spinner"""
        spinner = QLabel(parent)
        spinner.setFixedSize(size, size)
        
        # Create spinner animation
        movie = QPixmap(size, size)
        movie.fill(Qt.GlobalColor.transparent)
        
        # Style spinner
        spinner.setStyleSheet(f"""
            border: 3px solid rgba(255, 255, 255, 0.3);
            border-top: 3px solid {self.themes[self.current_theme]['primary']};
            border-radius: {size // 2}px;
        """)
        
        # Rotation animation
        rotation = QPropertyAnimation(spinner, b"rotation")
        rotation.setDuration(1000)
        rotation.setStartValue(0)
        rotation.setEndValue(360)
        rotation.setLoopCount(-1)
        rotation.start()
        
        return spinner
    
    def create_toast_notification(self, parent: QWidget, message: str,
                                 duration: int = 3000, type: str = 'info'):
        """Create toast notification"""
        toast = QFrame(parent)
        toast.setFrameStyle(QFrame.Shape.Box)
        
        # Layout
        layout = QHBoxLayout(toast)
        label = QLabel(message)
        layout.addWidget(label)
        
        # Style based on type
        colors = {
            'info': self.themes[self.current_theme]['primary'],
            'success': self.themes[self.current_theme]['success'],
            'warning': self.themes[self.current_theme]['warning'],
            'error': self.themes[self.current_theme]['error']
        }
        
        toast.setStyleSheet(f"""
            QFrame {{
                background-color: {colors.get(type, colors['info'])};
                border-radius: 5px;
                padding: 10px;
            }}
            QLabel {{
                color: white;
                font-weight: bold;
            }}
        """)
        
        # Position at bottom center
        toast.move(
            parent.width() // 2 - toast.width() // 2,
            parent.height() - 100
        )
        
        # Fade in
        self.animate_fade_in(toast)
        
        # Auto hide
        QTimer.singleShot(duration, lambda: self.animate_fade_out_and_delete(toast))
        
        toast.show()
        return toast
    
    def animate_fade_out_and_delete(self, widget: QWidget):
        """Fade out and delete widget"""
        animation = QPropertyAnimation(widget, b"windowOpacity")
        animation.setDuration(300)
        animation.setStartValue(1)
        animation.setEndValue(0)
        animation.finished.connect(widget.deleteLater)
        animation.start()
    
    def apply_theme(self, widget: QWidget, theme_name: str):
        """Apply theme to widget and children"""
        if theme_name not in self.themes:
            logger.error(f"Theme {theme_name} not found")
            return
        
        self.current_theme = theme_name
        theme = self.themes[theme_name]
        
        # Create stylesheet
        stylesheet = f"""
            QWidget {{
                background-color: {theme['background']};
                color: {theme['text']};
            }}
            QPushButton {{
                background-color: {theme['surface']};
                color: {theme['text']};
                border: 1px solid {theme['primary']};
                border-radius: 5px;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {theme['primary']};
                color: {theme['background']};
            }}
            QLabel {{
                color: {theme['text']};
            }}
            QLineEdit, QTextEdit {{
                background-color: {theme['surface']};
                color: {theme['text']};
                border: 1px solid {theme['text_secondary']};
                border-radius: 3px;
                padding: 5px;
            }}
            QScrollBar:vertical {{
                background: {theme['surface']};
                width: 10px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background: {theme['primary']};
                border-radius: 5px;
                min-height: 20px;
            }}
        """
        
        widget.setStyleSheet(stylesheet)
        self.theme_changed.emit(theme_name)
    
    def create_responsive_grid(self, parent: QWidget, items: List[QWidget],
                              columns: int = 3, spacing: int = 10) -> QGridLayout:
        """Create responsive grid layout"""
        layout = QGridLayout()
        layout.setSpacing(spacing)
        
        for i, item in enumerate(items):
            row = i // columns
            col = i % columns
            layout.addWidget(item, row, col)
        
        parent.setLayout(layout)
        return layout
    
    def enable_smooth_scrolling(self, scroll_area: QScrollArea):
        """Enable smooth scrolling for scroll area"""
        scroll_bar = scroll_area.verticalScrollBar()
        
        def smooth_scroll(value):
            current = scroll_bar.value()
            animation = QPropertyAnimation(scroll_bar, b"value")
            animation.setDuration(200)
            animation.setStartValue(current)
            animation.setEndValue(value)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            animation.start()
        
        # Override scrollbar behavior
        scroll_bar.valueChanged.connect(smooth_scroll)
    
    def create_parallax_effect(self, widget: QWidget, background: QPixmap,
                              speed: float = 0.5):
        """Create parallax scrolling effect"""
        def on_scroll(value):
            offset = int(value * speed)
            widget.setStyleSheet(f"""
                background-image: url({background});
                background-position: 0px {offset}px;
                background-repeat: no-repeat;
                background-attachment: fixed;
            """)
        
        return on_scroll
    
    def cleanup(self):
        """Clean up animations and effects"""
        for animation in self.animations.values():
            if animation:
                animation.stop()
        self.animations.clear()
        self.effects.clear()