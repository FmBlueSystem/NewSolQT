"""
Real-time Audio Visualizer with Advanced Effects
"""

import numpy as np
from PyQt6.QtCore import QTimer, Qt, pyqtSignal, QPointF, QRectF
from PyQt6.QtGui import QPainter, QPen, QColor, QBrush, QLinearGradient, QRadialGradient, QPainterPath
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QComboBox
import pyqtgraph as pg
from collections import deque
import logging

logger = logging.getLogger(__name__)


class RealtimeVisualizer(QWidget):
    """Advanced real-time audio visualizer"""
    
    # Visualization modes
    MODES = {
        'waveform': 'Waveform',
        'spectrum': 'Frequency Spectrum',
        'spectrogram': 'Spectrogram',
        'circular': 'Circular Spectrum',
        'bars': 'Bar Graph',
        'particles': 'Particle System',
        'radar': 'Radar Plot',
        '3d': '3D Spectrum'
    }
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode = 'spectrum'
        self.audio_data = np.zeros(1024)
        self.fft_data = np.zeros(512)
        self.history = deque(maxlen=100)
        self.color_scheme = 'neon'
        self.is_playing = False
        
        self.init_ui()
        self.setup_timers()
    
    def init_ui(self):
        """Initialize UI components"""
        layout = QVBoxLayout()
        
        # Control panel
        controls = QHBoxLayout()
        
        # Mode selector
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(list(self.MODES.values()))
        self.mode_combo.currentTextChanged.connect(self.change_mode)
        controls.addWidget(QLabel("Mode:"))
        controls.addWidget(self.mode_combo)
        
        # Sensitivity slider
        self.sensitivity_slider = QSlider(Qt.Orientation.Horizontal)
        self.sensitivity_slider.setRange(1, 100)
        self.sensitivity_slider.setValue(50)
        controls.addWidget(QLabel("Sensitivity:"))
        controls.addWidget(self.sensitivity_slider)
        
        # Color scheme selector
        self.color_combo = QComboBox()
        self.color_combo.addItems(['Neon', 'Rainbow', 'Fire', 'Ocean', 'Monochrome'])
        self.color_combo.currentTextChanged.connect(self.change_color_scheme)
        controls.addWidget(QLabel("Colors:"))
        controls.addWidget(self.color_combo)
        
        controls.addStretch()
        layout.addLayout(controls)
        
        # Main visualization area using pyqtgraph
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('k')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.plot_widget.setLabel('left', 'Amplitude')
        self.plot_widget.setLabel('bottom', 'Frequency (Hz)')
        
        # Create plot items
        self.plot_curve = self.plot_widget.plot(pen='w')
        
        layout.addWidget(self.plot_widget)
        
        # Custom visualization widget for advanced modes
        self.custom_viz = CustomVisualizationWidget()
        layout.addWidget(self.custom_viz)
        self.custom_viz.hide()
        
        self.setLayout(layout)
        
        # Style
        self.setStyleSheet("""
            QWidget {
                background-color: #000000;
            }
            QLabel {
                color: #00ffff;
                font-size: 12px;
            }
            QComboBox, QSlider {
                background-color: #1a1a1a;
                color: #00ffff;
                border: 1px solid #00ffff;
                border-radius: 3px;
                padding: 3px;
            }
        """)
    
    def setup_timers(self):
        """Setup update timers"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_visualization)
        self.update_timer.start(30)  # ~33 FPS
        
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.animate)
        self.animation_timer.start(50)  # Animation updates
    
    def update_audio_data(self, audio_data: np.ndarray):
        """Update with new audio data"""
        if len(audio_data) > 0:
            # Normalize and apply sensitivity
            sensitivity = self.sensitivity_slider.value() / 50.0
            self.audio_data = audio_data * sensitivity
            
            # Compute FFT
            if len(self.audio_data) >= 1024:
                fft = np.fft.rfft(self.audio_data[:1024])
                self.fft_data = np.abs(fft[:512])
                
                # Add to history for spectrogram
                self.history.append(self.fft_data.copy())
    
    def update_visualization(self):
        """Update the current visualization"""
        if self.mode == 'waveform':
            self.draw_waveform()
        elif self.mode == 'spectrum':
            self.draw_spectrum()
        elif self.mode == 'spectrogram':
            self.draw_spectrogram()
        elif self.mode == 'bars':
            self.draw_bars()
        elif self.mode in ['circular', 'particles', 'radar', '3d']:
            # Use custom widget for advanced visualizations
            self.plot_widget.hide()
            self.custom_viz.show()
            self.custom_viz.update_mode(self.mode, self.fft_data)
        else:
            self.plot_widget.show()
            self.custom_viz.hide()
    
    def draw_waveform(self):
        """Draw waveform visualization"""
        if len(self.audio_data) > 0:
            x = np.arange(len(self.audio_data))
            
            # Apply color based on scheme
            pen = self.get_pen_for_scheme()
            self.plot_curve.setData(x, self.audio_data, pen=pen)
            
            # Update axes
            self.plot_widget.setLabel('left', 'Amplitude')
            self.plot_widget.setLabel('bottom', 'Sample')
    
    def draw_spectrum(self):
        """Draw frequency spectrum"""
        if len(self.fft_data) > 0:
            # Create frequency axis
            freqs = np.fft.rfftfreq(1024, 1/44100)[:len(self.fft_data)]
            
            # Apply logarithmic scale
            fft_db = 20 * np.log10(self.fft_data + 1e-10)
            
            # Apply color gradient
            pen = self.get_pen_for_scheme()
            self.plot_curve.setData(freqs, fft_db, pen=pen)
            
            # Update axes
            self.plot_widget.setLabel('left', 'Magnitude (dB)')
            self.plot_widget.setLabel('bottom', 'Frequency (Hz)')
    
    def draw_spectrogram(self):
        """Draw spectrogram using history"""
        if len(self.history) > 10:
            # Create 2D array from history
            spectrogram_data = np.array(list(self.history)).T
            
            # Convert to image
            img = pg.ImageItem()
            img.setImage(spectrogram_data)
            
            # Apply colormap
            colormap = self.get_colormap()
            img.setLookupTable(colormap)
            
            self.plot_widget.clear()
            self.plot_widget.addItem(img)
    
    def draw_bars(self):
        """Draw bar graph visualization"""
        if len(self.fft_data) > 0:
            # Group frequencies into bands
            num_bars = 32
            bar_data = []
            
            for i in range(num_bars):
                start = i * len(self.fft_data) // num_bars
                end = (i + 1) * len(self.fft_data) // num_bars
                bar_data.append(np.mean(self.fft_data[start:end]))
            
            # Create bar graph
            x = np.arange(num_bars)
            self.plot_widget.clear()
            
            # Create gradient bars
            for i, height in enumerate(bar_data):
                color = self.get_bar_color(i, num_bars)
                bar = pg.BarGraphItem(x=[i], height=[height], width=0.8, brush=color)
                self.plot_widget.addItem(bar)
    
    def get_pen_for_scheme(self):
        """Get pen based on color scheme"""
        colors = {
            'neon': pg.mkPen(color=(0, 255, 255), width=2),
            'rainbow': pg.mkPen(color=(255, 0, 255), width=2),
            'fire': pg.mkPen(color=(255, 100, 0), width=2),
            'ocean': pg.mkPen(color=(0, 100, 255), width=2),
            'monochrome': pg.mkPen(color=(255, 255, 255), width=1)
        }
        return colors.get(self.color_scheme.lower(), colors['neon'])
    
    def get_colormap(self):
        """Get colormap for spectrogram"""
        # Create custom colormap
        colors = []
        if self.color_scheme.lower() == 'neon':
            colors = [(0, 0, 0), (0, 255, 255), (255, 0, 255)]
        elif self.color_scheme.lower() == 'fire':
            colors = [(0, 0, 0), (255, 0, 0), (255, 255, 0)]
        elif self.color_scheme.lower() == 'ocean':
            colors = [(0, 0, 50), (0, 50, 100), (0, 200, 255)]
        else:
            colors = [(0, 0, 0), (128, 128, 128), (255, 255, 255)]
        
        # Create lookup table
        lut = np.zeros((256, 3), dtype=np.uint8)
        for i in range(256):
            idx = i * (len(colors) - 1) / 255
            idx_low = int(idx)
            idx_high = min(idx_low + 1, len(colors) - 1)
            
            t = idx - idx_low
            for j in range(3):
                lut[i, j] = int((1 - t) * colors[idx_low][j] + t * colors[idx_high][j])
        
        return lut
    
    def get_bar_color(self, index, total):
        """Get color for bar based on index"""
        if self.color_scheme.lower() == 'rainbow':
            hue = index * 360 / total
            return pg.mkBrush(QColor.fromHsv(int(hue), 255, 255))
        elif self.color_scheme.lower() == 'neon':
            intensity = 100 + (index * 155 / total)
            return pg.mkBrush(0, int(intensity), int(intensity))
        else:
            intensity = 50 + (index * 205 / total)
            return pg.mkBrush(int(intensity), int(intensity), int(intensity))
    
    def change_mode(self, mode_text):
        """Change visualization mode"""
        for key, value in self.MODES.items():
            if value == mode_text:
                self.mode = key
                break
    
    def change_color_scheme(self, scheme):
        """Change color scheme"""
        self.color_scheme = scheme.lower()
    
    def animate(self):
        """Animation effects"""
        # Add smooth transitions and effects
        pass
    
    def set_playing(self, is_playing):
        """Set playing state"""
        self.is_playing = is_playing
        self.custom_viz.set_playing(is_playing)


class CustomVisualizationWidget(QWidget):
    """Custom widget for advanced visualizations"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode = 'circular'
        self.fft_data = np.zeros(64)
        self.rotation_angle = 0
        self.particles = []
        self.is_playing = False
        
        self.setMinimumHeight(400)
        
        # Animation timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update)
        self.timer.start(30)
    
    def update_mode(self, mode, fft_data):
        """Update visualization mode and data"""
        self.mode = mode
        if len(fft_data) > 0:
            # Downsample for performance
            self.fft_data = fft_data[::8][:64]
    
    def set_playing(self, is_playing):
        """Set playing state"""
        self.is_playing = is_playing
    
    def paintEvent(self, event):
        """Custom painting"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Black background
        painter.fillRect(self.rect(), QColor(0, 0, 0))
        
        if self.mode == 'circular':
            self.draw_circular_spectrum(painter)
        elif self.mode == 'particles':
            self.draw_particle_system(painter)
        elif self.mode == 'radar':
            self.draw_radar_plot(painter)
        elif self.mode == '3d':
            self.draw_3d_spectrum(painter)
    
    def draw_circular_spectrum(self, painter):
        """Draw circular spectrum visualization"""
        center = QPointF(self.width() / 2, self.height() / 2)
        max_radius = min(self.width(), self.height()) / 3
        
        # Rotate visualization
        if self.is_playing:
            self.rotation_angle += 1
        
        painter.translate(center)
        painter.rotate(self.rotation_angle)
        
        num_bars = len(self.fft_data)
        angle_step = 360 / num_bars
        
        for i, value in enumerate(self.fft_data):
            angle = i * angle_step
            
            # Calculate bar height based on FFT value
            bar_height = min(value * 2, max_radius)
            
            # Create gradient for bar
            gradient = QLinearGradient(0, 0, 0, bar_height)
            gradient.setColorAt(0, QColor(0, 255, 255, 100))
            gradient.setColorAt(0.5, QColor(255, 0, 255, 150))
            gradient.setColorAt(1, QColor(255, 255, 0, 200))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            
            # Draw bar
            painter.save()
            painter.rotate(angle)
            
            # Draw rectangle
            rect = QRectF(-2, 0, 4, bar_height)
            painter.drawRect(rect)
            
            # Draw glow effect
            painter.setPen(QPen(QColor(255, 255, 255, 50), 1))
            painter.drawLine(QPointF(0, 0), QPointF(0, bar_height))
            
            painter.restore()
        
        painter.resetTransform()
        
        # Draw center circle
        painter.setPen(QPen(QColor(0, 255, 255), 2))
        painter.setBrush(QBrush(QColor(0, 0, 0)))
        painter.drawEllipse(center, 20, 20)
    
    def draw_particle_system(self, painter):
        """Draw particle system based on audio"""
        # Generate particles based on FFT peaks
        if self.is_playing and len(self.fft_data) > 0:
            # Find peaks in FFT data
            threshold = np.mean(self.fft_data) * 1.5
            for i, value in enumerate(self.fft_data):
                if value > threshold and len(self.particles) < 100:
                    # Create new particle
                    particle = {
                        'x': self.width() / 2,
                        'y': self.height() / 2,
                        'vx': np.random.randn() * value,
                        'vy': np.random.randn() * value,
                        'life': 100,
                        'color': QColor.fromHsv(int(i * 360 / len(self.fft_data)), 255, 255)
                    }
                    self.particles.append(particle)
        
        # Update and draw particles
        alive_particles = []
        for particle in self.particles:
            # Update position
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['life'] -= 2
            
            if particle['life'] > 0:
                alive_particles.append(particle)
                
                # Draw particle with glow
                alpha = int(particle['life'] * 255 / 100)
                color = QColor(particle['color'])
                color.setAlpha(alpha)
                
                painter.setPen(QPen(Qt.PenStyle.NoPen))
                painter.setBrush(QBrush(color))
                
                # Draw with size based on life
                size = particle['life'] / 10
                painter.drawEllipse(QPointF(particle['x'], particle['y']), size, size)
        
        self.particles = alive_particles
    
    def draw_radar_plot(self, painter):
        """Draw radar plot visualization"""
        center = QPointF(self.width() / 2, self.height() / 2)
        max_radius = min(self.width(), self.height()) / 2.5
        
        # Draw grid
        painter.setPen(QPen(QColor(0, 255, 255, 50), 1))
        for i in range(1, 6):
            radius = max_radius * i / 5
            painter.drawEllipse(center, radius, radius)
        
        # Draw data
        if len(self.fft_data) > 0:
            path = QPainterPath()
            num_points = len(self.fft_data)
            
            for i, value in enumerate(self.fft_data):
                angle = i * 2 * np.pi / num_points - np.pi / 2
                radius = min(value * 5, max_radius)
                
                x = center.x() + radius * np.cos(angle)
                y = center.y() + radius * np.sin(angle)
                
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            
            path.closeSubpath()
            
            # Fill with gradient
            gradient = QRadialGradient(center, max_radius)
            gradient.setColorAt(0, QColor(255, 0, 255, 100))
            gradient.setColorAt(1, QColor(0, 255, 255, 50))
            
            painter.setPen(QPen(QColor(0, 255, 255), 2))
            painter.setBrush(QBrush(gradient))
            painter.drawPath(path)
    
    def draw_3d_spectrum(self, painter):
        """Draw pseudo-3D spectrum"""
        # Simple 3D effect using perspective
        width = self.width()
        height = self.height()
        
        # Draw bars with perspective
        num_bars = len(self.fft_data)
        bar_width = width / (num_bars * 2)
        
        for i, value in enumerate(self.fft_data):
            # Calculate 3D position
            x = i * bar_width * 2 + bar_width
            bar_height = min(value * 5, height * 0.7)
            
            # Create 3D effect with gradients
            gradient = QLinearGradient(x, height, x, height - bar_height)
            gradient.setColorAt(0, QColor(0, 100, 255))
            gradient.setColorAt(0.5, QColor(0, 200, 255))
            gradient.setColorAt(1, QColor(255, 255, 255))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            
            # Draw bar with perspective
            points = [
                QPointF(x, height),
                QPointF(x + bar_width, height),
                QPointF(x + bar_width * 0.8, height - bar_height),
                QPointF(x + bar_width * 0.2, height - bar_height)
            ]
            
            painter.drawPolygon(points)