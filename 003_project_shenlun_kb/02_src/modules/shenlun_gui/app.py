"""PySide6 desktop application for the shenlun knowledge base."""

from __future__ import annotations

import os
import subprocess
import sys
import math
from datetime import date, datetime
from pathlib import Path

from shenlun_harness.config import AppConfig
from shenlun_harness.store import MemoryStore

from .config import GuiConfig
from .scheduler import DailyScheduler
from .secrets import GuiSecretStore
from .services import DashboardService, DoctorService, SearchService, VisualizationService


def smoke_test(bundle_root: Path) -> int:
    try:
        from PySide6 import QtCore
    except Exception as exc:
        print(f"GUI smoke test failed: PySide6 import error: {exc}")
        return 2

    bundle_root = Path(bundle_root).resolve()
    config = AppConfig.from_json(bundle_root / "02_src" / "configs" / "default_config.json")
    store = MemoryStore(config.database_path)
    store.initialize()
    summary = DashboardService(store).summary()
    print(f"GUI smoke test OK: PySide6={QtCore.__version__}, articles={summary['article_count']}, materials={summary['material_count']}")
    return 0


def run_app(bundle_root: Path) -> int:
    try:
        from PySide6.QtCore import QObject, QThread, QTime, QTimer, Qt, Signal
        from PySide6.QtGui import QColor, QPainter, QPen
        from PySide6.QtWidgets import (
            QApplication,
            QCheckBox,
            QComboBox,
            QFormLayout,
            QGridLayout,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QMessageBox,
            QPushButton,
            QSpinBox,
            QTabWidget,
            QTableWidget,
            QTableWidgetItem,
            QTextEdit,
            QTimeEdit,
            QVBoxLayout,
            QWidget,
        )
    except ModuleNotFoundError:
        print("PySide6 is not installed. Install GUI dependencies first: pip install -r 02_src/configs/requirements-gui.txt")
        return 2

    bundle_root = Path(bundle_root).resolve()
    config = AppConfig.from_json(bundle_root / "02_src" / "configs" / "default_config.json")
    project_root = config.project_root
    gui_config_path = project_root / "02_src" / "configs" / "gui_config.json"
    gui_config = GuiConfig.load(gui_config_path)
    store = MemoryStore(config.database_path)
    store.initialize()
    secret_store = GuiSecretStore()
    secret_store.apply_to_environment()

    from importlib import util

    cli_path = bundle_root / "02_src" / "scripts" / "shenlun.py"
    cli_spec = util.spec_from_file_location("shenlun_cli_for_gui", cli_path)
    if cli_spec is None or cli_spec.loader is None:
        print(f"Cannot load CLI entrypoint: {cli_path}")
        return 2
    cli_module = util.module_from_spec(cli_spec)
    cli_spec.loader.exec_module(cli_module)

    class Worker(QObject):
        log = Signal(str)
        done = Signal(dict)
        failed = Signal(str)

        def __init__(self, action, *args, **kwargs):
            super().__init__()
            self.action = action
            self.args = args
            self.kwargs = kwargs

        def run(self):
            try:
                result = self.action(*self.args, **self.kwargs)
                self.done.emit(result if isinstance(result, dict) else {"result": result})
            except Exception as exc:  # GUI boundary
                self.failed.emit(str(exc))

    class BarChartWidget(QWidget):
        def __init__(self, empty_text: str = "暂无数据"):
            super().__init__()
            self.rows = []
            self.empty_text = empty_text
            self.setMinimumHeight(320)

        def set_rows(self, rows: list[dict], label_key: str, value_key: str):
            self.rows = [(str(row.get(label_key, "")), int(row.get(value_key, 0))) for row in rows if row.get(value_key, 0)]
            self.update()

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            rect = self.rect().adjusted(16, 16, -16, -16)
            painter.fillRect(self.rect(), QColor("#ffffff"))
            if not self.rows:
                painter.setPen(QColor("#666666"))
                painter.drawText(rect, Qt.AlignCenter, self.empty_text)
                return
            max_value = max(value for _, value in self.rows) or 1
            row_height = max(24, min(36, rect.height() // max(len(self.rows), 1)))
            label_width = min(180, max(100, rect.width() // 4))
            bar_left = rect.left() + label_width + 16
            bar_width = max(20, rect.width() - label_width - 96)
            for index, (label, value) in enumerate(self.rows):
                y = rect.top() + index * row_height
                if y + row_height > rect.bottom():
                    break
                painter.setPen(QColor("#333333"))
                painter.drawText(rect.left(), y, label_width, row_height, Qt.AlignVCenter | Qt.AlignRight, label[:18])
                fill_width = int(bar_width * value / max_value)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#4f7cff"))
                painter.drawRoundedRect(bar_left, y + 5, fill_width, row_height - 10, 4, 4)
                painter.setPen(QColor("#333333"))
                painter.drawText(bar_left + bar_width + 8, y, 80, row_height, Qt.AlignVCenter, str(value))

    class PieChartWidget(QWidget):
        COLORS = ["#4f7cff", "#18a058", "#f0a020", "#d03050", "#8a5cf6", "#00a2ae"]

        def __init__(self):
            super().__init__()
            self.rows = []
            self.setMinimumHeight(300)

        def set_counts(self, counts: dict[str, int]):
            self.rows = [(key, int(value)) for key, value in counts.items() if value]
            self.update()

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.fillRect(self.rect(), QColor("#ffffff"))
            if not self.rows:
                painter.setPen(QColor("#666666"))
                painter.drawText(self.rect(), Qt.AlignCenter, "暂无素材类型数据")
                return
            total = sum(value for _, value in self.rows)
            size = min(self.width() // 2, self.height() - 40, 220)
            pie_rect = self.rect().adjusted(20, 20, -(self.width() - 20 - size), -(self.height() - 20 - size))
            start = 0
            for index, (_, value) in enumerate(self.rows):
                span = int(5760 * value / total)
                painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawPie(pie_rect, start, span)
                start += span
            legend_x = pie_rect.right() + 28
            legend_y = pie_rect.top()
            for index, (label, value) in enumerate(self.rows):
                color = QColor(self.COLORS[index % len(self.COLORS)])
                y = legend_y + index * 28
                painter.setPen(Qt.NoPen)
                painter.setBrush(color)
                painter.drawRect(legend_x, y + 6, 14, 14)
                painter.setPen(QColor("#333333"))
                painter.drawText(legend_x + 22, y, 240, 26, Qt.AlignVCenter, f"{label}：{value}（{value / total:.1%}）")

    class TrendChartWidget(QWidget):
        def __init__(self):
            super().__init__()
            self.daily = []
            self.setMinimumHeight(280)

        def set_daily(self, daily: list[dict]):
            self.daily = daily
            self.update()

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.fillRect(self.rect(), QColor("#ffffff"))
            rect = self.rect().adjusted(48, 24, -24, -48)
            if not self.daily:
                painter.setPen(QColor("#666666"))
                painter.drawText(self.rect(), Qt.AlignCenter, "暂无时间趋势数据")
                return
            max_value = max([1, *(row.get("articles", 0) for row in self.daily), *(row.get("materials", 0) for row in self.daily)])
            painter.setPen(QColor("#cccccc"))
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())
            painter.drawLine(rect.bottomLeft(), rect.topLeft())

            def points(key: str):
                result = []
                width_step = rect.width() / max(len(self.daily) - 1, 1)
                for index, row in enumerate(self.daily):
                    x = rect.left() + index * width_step
                    y = rect.bottom() - (rect.height() * row.get(key, 0) / max_value)
                    result.append((x, y))
                return result

            for key, color, label in [("articles", QColor("#4f7cff"), "文章"), ("materials", QColor("#18a058"), "素材")]:
                pts = points(key)
                painter.setPen(QPen(color, 2))
                for left, right in zip(pts, pts[1:]):
                    painter.drawLine(int(left[0]), int(left[1]), int(right[0]), int(right[1]))
                painter.setBrush(color)
                for x, y in pts:
                    painter.drawEllipse(int(x) - 3, int(y) - 3, 6, 6)
                painter.drawText(rect.left() + (0 if key == "articles" else 70), rect.bottom() + 24, label)

    class NetworkGraphWidget(QWidget):
        def __init__(self):
            super().__init__()
            self.graph = {"nodes": [], "edges": []}
            self.setMinimumHeight(500)

        def set_graph(self, graph: dict):
            self.graph = graph or {"nodes": [], "edges": []}
            self.update()

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.fillRect(self.rect(), QColor("#ffffff"))
            nodes = self.graph.get("nodes", [])
            edges = self.graph.get("edges", [])
            if not nodes:
                painter.setPen(QColor("#666666"))
                painter.drawText(self.rect(), Qt.AlignCenter, "暂无网络图数据")
                return
            rect = self.rect().adjusted(24, 24, -24, -24)
            by_type = {"theme": [], "material": [], "article": []}
            for node in nodes:
                by_type.setdefault(node.get("type", "material"), []).append(node)
            x_positions = {
                "theme": rect.left() + rect.width() * 0.18,
                "material": rect.left() + rect.width() * 0.50,
                "article": rect.left() + rect.width() * 0.82,
            }
            positions = {}
            for node_type, type_nodes in by_type.items():
                step = rect.height() / max(len(type_nodes), 1)
                for index, node in enumerate(type_nodes):
                    positions[node["id"]] = (x_positions.get(node_type, rect.center().x()), rect.top() + step * (index + 0.5))
            painter.setPen(QPen(QColor("#d9dee8"), 1))
            for edge in edges[:180]:
                source = positions.get(edge.get("source"))
                target = positions.get(edge.get("target"))
                if source and target:
                    painter.drawLine(int(source[0]), int(source[1]), int(target[0]), int(target[1]))
            colors = {"theme": QColor("#8a5cf6"), "material": QColor("#4f7cff"), "article": QColor("#18a058")}
            for node in nodes:
                x, y = positions.get(node["id"], (0, 0))
                color = colors.get(node.get("type"), QColor("#666666"))
                painter.setBrush(color)
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawEllipse(int(x) - 7, int(y) - 7, 14, 14)

            def short_label(value: str, max_chars: int) -> str:
                text = str(value or "")
                return text if len(text) <= max_chars else text[: max_chars - 1] + "…"

            painter.setPen(QColor("#333333"))
            for node_type, type_nodes in by_type.items():
                step = rect.height() / max(len(type_nodes), 1)
                stride = 1 if step >= 18 else max(1, math.ceil(18 / max(step, 1)))
                for index, node in enumerate(type_nodes):
                    if index % stride != 0:
                        continue
                    x, y = positions.get(node["id"], (0, 0))
                    label = short_label(str(node.get("label", "")), 10 if node_type == "theme" else 13)
                    if node_type == "theme":
                        painter.drawText(int(x) - 138, int(y) - 10, 126, 20, Qt.AlignVCenter | Qt.AlignRight, label)
                    else:
                        painter.drawText(int(x) + 12, int(y) - 10, 130, 20, Qt.AlignVCenter, label)

    class MainWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("人民日报申论知识库")
            self.resize(1100, 760)
            self.task_running = False
            self.scheduler = DailyScheduler(gui_config)
            self.worker_thread = None
            self.worker = None

            self.tabs = QTabWidget()
            self.setCentralWidget(self.tabs)
            self.log_text = QTextEdit(readOnly=True)
            self.search_input = QLineEdit()
            self.search_table = QTableWidget(0, 5)
            self.deepseek_input = QLineEdit()
            self.dashscope_input = QLineEdit()
            self.schedule_enabled = QCheckBox("启用每日定时采集")
            self.schedule_time = QTimeEdit()
            self.schedule_limit = QSpinBox()
            self.limit_spin = QSpinBox()
            self.visual_overview_text = QTextEdit(readOnly=True)
            self.theme_chart = BarChartWidget("暂无主题分布数据")
            self.trend_chart = TrendChartWidget()
            self.trend_days = QComboBox()
            self.kind_chart = PieChartWidget()
            self.network_chart = NetworkGraphWidget()
            self.network_detail = QTextEdit(readOnly=True)
            self.search_quality_text = QTextEdit(readOnly=True)

            self._build_dashboard_tab()
            self._build_collect_tab()
            self._build_search_tab()
            self._build_settings_tab()
            self.tabs.addTab(self.log_text, "日志")

            self.timer = QTimer(self)
            self.timer.timeout.connect(self._check_schedule)
            self.timer.start(30000)
            self.refresh_visualizations()

        def _build_dashboard_tab(self):
            tab = QWidget()
            layout = QVBoxLayout(tab)
            refresh = QPushButton("刷新仪表盘")
            refresh.clicked.connect(self.refresh_visualizations)
            layout.addWidget(refresh)

            visual_tabs = QTabWidget()

            overview_tab = QWidget()
            overview_layout = QVBoxLayout(overview_tab)
            overview_layout.addWidget(self.visual_overview_text)
            visual_tabs.addTab(overview_tab, "总览")

            theme_tab = QWidget()
            theme_layout = QVBoxLayout(theme_tab)
            theme_layout.addWidget(QLabel("主题分布图：各主题素材数量（Top 20）"))
            theme_layout.addWidget(self.theme_chart)
            visual_tabs.addTab(theme_tab, "主题分布")

            trend_tab = QWidget()
            trend_layout = QVBoxLayout(trend_tab)
            trend_row = QHBoxLayout()
            self.trend_days.addItems(["7", "30", "90"])
            self.trend_days.setCurrentText("30")
            self.trend_days.currentTextChanged.connect(lambda _: self.refresh_visualizations())
            trend_row.addWidget(QLabel("时间窗口"))
            trend_row.addWidget(self.trend_days)
            trend_row.addStretch()
            trend_layout.addLayout(trend_row)
            trend_layout.addWidget(self.trend_chart)
            visual_tabs.addTab(trend_tab, "时间趋势")

            kind_tab = QWidget()
            kind_layout = QVBoxLayout(kind_tab)
            kind_layout.addWidget(QLabel("素材类型图：观点 / 论据 / 金句 / 案例"))
            kind_layout.addWidget(self.kind_chart)
            visual_tabs.addTab(kind_tab, "素材类型")

            network_tab = QWidget()
            network_layout = QVBoxLayout(network_tab)
            network_layout.addWidget(QLabel("主题-素材-原文网络图：紫色=主题，蓝色=素材，绿色=原文"))
            network_layout.addWidget(self.network_chart)
            network_layout.addWidget(self.network_detail)
            visual_tabs.addTab(network_tab, "主题网络")

            quality_tab = QWidget()
            quality_layout = QVBoxLayout(quality_tab)
            quality_layout.addWidget(self.search_quality_text)
            visual_tabs.addTab(quality_tab, "检索质量")

            layout.addWidget(visual_tabs)
            self.tabs.addTab(tab, "仪表盘")

        def _build_collect_tab(self):
            tab = QWidget()
            layout = QVBoxLayout(tab)

            row = QHBoxLayout()
            self.limit_spin.setRange(1, 100)
            self.limit_spin.setValue(3)
            dry = QPushButton("Dry-run 预览")
            dry.clicked.connect(lambda: self.run_sync(dry_run=True, no_run=False, scheduled=False))
            run = QPushButton("采集并完整处理")
            run.clicked.connect(lambda: self.run_sync(dry_run=False, no_run=False, scheduled=False))
            row.addWidget(QLabel("数量"))
            row.addWidget(self.limit_spin)
            row.addWidget(dry)
            row.addWidget(run)
            layout.addLayout(row)

            form = QFormLayout()
            self.schedule_enabled.setChecked(gui_config.schedule_enabled)
            self.schedule_time.setTime(QTime.fromString(gui_config.schedule_time, "HH:mm"))
            self.schedule_limit.setRange(1, 100)
            self.schedule_limit.setValue(gui_config.schedule_limit)
            save_schedule = QPushButton("保存定时设置")
            save_schedule.clicked.connect(self.save_schedule)
            form.addRow(self.schedule_enabled)
            form.addRow("每日时间", self.schedule_time)
            form.addRow("每次数量", self.schedule_limit)
            form.addRow(save_schedule)
            layout.addLayout(form)
            self.tabs.addTab(tab, "采集")

        def _build_search_tab(self):
            tab = QWidget()
            layout = QVBoxLayout(tab)
            row = QHBoxLayout()
            button = QPushButton("搜索")
            button.clicked.connect(self.run_search)
            row.addWidget(self.search_input)
            row.addWidget(button)
            layout.addLayout(row)
            self.search_table.setHorizontalHeaderLabels(["类型", "内容", "证据", "主题", "来源ID"])
            layout.addWidget(self.search_table)
            self.tabs.addTab(tab, "搜索")

        def _build_settings_tab(self):
            tab = QWidget()
            layout = QVBoxLayout(tab)
            form = QFormLayout()
            self.deepseek_input.setEchoMode(QLineEdit.Password)
            self.dashscope_input.setEchoMode(QLineEdit.Password)
            form.addRow("DeepSeek API Key", self.deepseek_input)
            form.addRow("百炼 API Key", self.dashscope_input)
            save = QPushButton("保存 API Key 到 Windows Credential Manager")
            save.clicked.connect(self.save_secrets)
            doctor = QPushButton("运行 doctor")
            doctor.clicked.connect(self.run_doctor)
            open_vault = QPushButton("打开 Obsidian Vault 文件夹")
            open_vault.clicked.connect(lambda: os.startfile(config.obsidian_vault_dir))
            layout.addLayout(form)
            layout.addWidget(save)
            layout.addWidget(doctor)
            layout.addWidget(open_vault)
            layout.addWidget(QLabel(f"SQLite: {config.database_path}"))
            layout.addWidget(QLabel(f"Vault: {config.obsidian_vault_dir}"))
            self.tabs.addTab(tab, "设置")

        def append_log(self, message: str):
            self.log_text.append(f"{datetime.now().strftime('%H:%M:%S')} {message}")

        def refresh_visualizations(self):
            service = VisualizationService(store)
            summary = DashboardService(store).summary()
            overview = service.overview()
            theme_distribution = service.theme_distribution(limit=20)
            days = int(self.trend_days.currentText() or "30") if self.trend_days.count() else 30
            trends = service.time_trends(days=days)
            kinds = service.material_kind_distribution()
            graph = service.network_graph(limit=60, theme_limit=12, material_limit=24, article_limit=12)
            quality = service.search_quality(limit=20)

            overview_lines = [
                "## 知识库总览",
                "",
                f"文章数：{overview['article_count']}",
                f"素材数：{overview['material_count']}",
                f"主题数：{overview['theme_count']}",
                f"已审核：{overview['reviewed_count']}",
                f"待审核：{overview['pending_count']}",
                f"最近更新时间：{overview['latest_updated_at'] or '暂无'}",
                "",
                "## 素材分类",
                str(summary["materials_by_kind"] or {}),
                "",
                "## 处理状态",
                str(summary["stages"] or {}),
                "",
                "## 主题 TopN",
            ]
            if summary["top_themes"]:
                overview_lines.extend([f"- {theme}：{count}" for theme, count in summary["top_themes"]])
            else:
                overview_lines.append("暂无主题。")
            overview_lines.extend(["", "## 最近文章"])
            if summary["recent_articles"]:
                for article in summary["recent_articles"]:
                    overview_lines.append(f"- {article['published_at']} [{article['stage']}] {article['title']}")
            else:
                overview_lines.append("暂无文章。")
            self.visual_overview_text.setPlainText("\n".join(overview_lines))

            self.theme_chart.set_rows(theme_distribution, "theme", "count")
            self.trend_chart.set_daily(trends["daily"])
            self.kind_chart.set_counts(kinds["counts"])
            self.network_chart.set_graph(graph)

            hot_lines = ["## 热点主题", ""]
            if trends["hot_themes"]:
                hot_lines.extend([f"- {item['theme']}：{item['count']}" for item in trends["hot_themes"]])
            else:
                hot_lines.append("暂无热点主题。")
            graph_meta = graph.get("meta", {})
            hot_lines.extend(
                [
                    "",
                    "## 当前网络图范围",
                    f"- 主题：显示 {graph_meta.get('theme_displayed', 0)} / 共 {graph_meta.get('theme_total', 0)}",
                    f"- 素材：显示 {graph_meta.get('material_displayed', 0)} / 共 {graph_meta.get('material_total', 0)}",
                    f"- 原文：显示 {graph_meta.get('article_displayed', 0)} / 共 {graph_meta.get('article_total', 0)}",
                    f"- 节点数：{len(graph['nodes'])}",
                    f"- 边数：{len(graph['edges'])}",
                    "",
                    "说明：为避免拥挤，主题网络默认只展示热点主题和其高关联素材；完整反链仍保留在 Obsidian 主题地图中。",
                ]
            )
            self.network_detail.setPlainText("\n".join(hot_lines))

            quality_lines = [
                "## 检索质量",
                "",
                f"搜索次数：{quality['total_searches']}",
                f"平均命中数：{quality['average_result_count']:.2f}",
                f"反馈采纳率：{quality['feedback_acceptance_rate']:.1%}",
                f"反馈数：{quality['feedback_count']}，采纳数：{quality['accepted_feedback_count']}",
                "",
                "## 热门查询",
            ]
            if quality["top_queries"]:
                quality_lines.extend([f"- {item['query']}：{item['count']}" for item in quality["top_queries"]])
            else:
                quality_lines.append("暂无查询记录。")
            quality_lines.extend(["", "## 最近查询"])
            if quality["recent_queries"]:
                quality_lines.extend(
                    [
                        f"- {item['created_at']} [{item['source']}] {item['query']}（命中 {item['result_count']}）"
                        for item in quality["recent_queries"]
                    ]
                )
            else:
                quality_lines.append("暂无查询记录。")
            quality_lines.extend(["", "## 命中素材 TopN"])
            if quality["top_hit_materials"]:
                quality_lines.extend([f"- {item['material_id']}：{item['count']}" for item in quality["top_hit_materials"]])
            else:
                quality_lines.append("暂无命中记录。")
            self.search_quality_text.setPlainText("\n".join(quality_lines))

        def save_schedule(self):
            gui_config.schedule_enabled = self.schedule_enabled.isChecked()
            gui_config.schedule_time = self.schedule_time.time().toString("HH:mm")
            gui_config.schedule_limit = self.schedule_limit.value()
            gui_config.save(gui_config_path)
            self.scheduler = DailyScheduler(gui_config)
            self.append_log("定时采集设置已保存")

        def save_secrets(self):
            if self.deepseek_input.text().strip():
                secret_store.set_secret("DEEPSEEK_API_KEY", self.deepseek_input.text().strip())
            if self.dashscope_input.text().strip():
                secret_store.set_secret("DASHSCOPE_API_KEY", self.dashscope_input.text().strip())
            secret_store.apply_to_environment()
            self.append_log("API Key 已保存")

        def run_doctor(self):
            report = DoctorService(config, secret_store).diagnose()
            self.append_log(f"doctor: {report}")

        def run_search(self):
            query = self.search_input.text().strip()
            if not query:
                return
            try:
                rows = SearchService(store, config).search(query, limit=20)
            except Exception as exc:
                QMessageBox.warning(self, "搜索失败", str(exc))
                return
            self.search_table.setRowCount(len(rows))
            for row_index, item in enumerate(rows):
                values = [
                    item.get("kind", ""),
                    item.get("content", ""),
                    item.get("evidence", ""),
                    ", ".join(item.get("themes", [])),
                    item.get("article_id", ""),
                ]
                for col, value in enumerate(values):
                    self.search_table.setItem(row_index, col, QTableWidgetItem(str(value)))
            self.refresh_visualizations()

        def run_sync(self, *, dry_run: bool, no_run: bool, scheduled: bool):
            if self.task_running:
                self.append_log("已有任务运行中，跳过本次采集")
                return
            secret_store.apply_to_environment()
            limit = self.schedule_limit.value() if scheduled else self.limit_spin.value()
            self.append_log(f"开始{'定时' if scheduled else '手动'}采集 dry_run={dry_run} limit={limit}")

            def action():
                return cli_module.sync_articles(store=store, config=config, limit=limit, dry_run=dry_run, no_run=no_run)

            self._start_worker(action, on_done=lambda result: self._sync_done(result, scheduled))

        def _sync_done(self, result: dict, scheduled: bool):
            if scheduled:
                self.scheduler.mark_run(date.today())
                gui_config.save(gui_config_path)
            self.append_log(f"sync 完成：{result}")
            self.refresh_visualizations()

        def _start_worker(self, action, on_done):
            self.task_running = True
            self.worker_thread = QThread()
            self.worker = Worker(action)
            self.worker.moveToThread(self.worker_thread)
            self.worker_thread.started.connect(self.worker.run)
            self.worker.done.connect(on_done)
            self.worker.done.connect(self._worker_finished)
            self.worker.failed.connect(self._worker_failed)
            self.worker_thread.start()

        def _worker_failed(self, message: str):
            self.append_log(f"任务失败：{message}")
            self._worker_finished()

        def _worker_finished(self):
            self.task_running = False
            if self.worker_thread:
                self.worker_thread.quit()
                self.worker_thread.wait()
            self.worker_thread = None
            self.worker = None

        def _check_schedule(self):
            now = datetime.now()
            if self.scheduler.should_run(now.date(), now.time(), task_running=self.task_running):
                self.run_sync(dry_run=False, no_run=False, scheduled=True)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
