class AppTheme:
    COLORS = {
        'primary': '#009900',
        'primary_hover': '#33CC33',
        'primary_border': '#006600',
        'success': '#7DA87B',
        'warning': '#D4A344',
        'danger': '#B94E48',
        'flash_red': '#FF0000',
        'background': '#F0F4F8',
        'text': '#2C3E50',
        'highlight': '#FFF3CD',
        'border': '#006600',
        'content_bg': '#FFFFFF',
        'label_bg': '#009900',
        'container_bg': '#FFFFFF'
    }

    @staticmethod
    def get_stylesheet():
        return f"""
        QMainWindow {{
            background-color: {AppTheme.COLORS['background']};
        }}
        QPushButton {{
            background-color: {AppTheme.COLORS['primary']};
            color: white;
            font-weight: bold;
            border: 3px solid {AppTheme.COLORS['border']};
            padding: 2px 8px;
            min-width: 60px;
        }}
        QPushButton:hover {{
            background-color: {AppTheme.COLORS['primary_hover']};
        }}
        QPushButton[style="danger"] {{
            background-color: {AppTheme.COLORS['danger']};
            color: white;
            font-weight: bold;
            border: 3px solid {AppTheme.COLORS['border']};
            padding: 2px 8px;
            min-width: 60px;
        }}
        QPushButton[style="danger"]:hover {{
            background-color: #D1605A;
        }}
        QPushButton:disabled, QPushButton[style="danger"]:disabled {{
            background-color: #cccccc;
            color: #666666;
        }}
        QCheckBox {{
            background-color: {AppTheme.COLORS['highlight']};
            color: {AppTheme.COLORS['text']};
            padding: 2px;
        }}
        QGroupBox {{
            border: 1px solid {AppTheme.COLORS['border']};
            border-radius: 4px;
            margin-top: 8px;
            padding: 5px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
        }}
        """