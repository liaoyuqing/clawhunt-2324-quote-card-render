"""模板参数装载。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..errors import TemplateNotFoundError

TEMPLATE_IDS = ("vertical_light", "vertical_dark", "square_light", "square_dark")


@dataclass(frozen=True)
class Template:
    template_id: str
    width: int
    height: int
    params: dict

    def __getitem__(self, key):
        return self.params[key]


class TemplateRegistry:
    """从 JSON 参数文件装载 4 个模板。"""

    def __init__(self, config_path: str | Path):
        raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
        self._templates: dict[str, Template] = {}
        for key, params in raw["templates"].items():
            self._templates[key] = Template(
                template_id=params["template_id"],
                width=int(params["width"]),
                height=int(params["height"]),
                params=params,
            )

    def get(self, template_id: str) -> Template:
        template = self._templates.get(template_id)
        if template is None:
            raise TemplateNotFoundError(
                f"未知模板 {template_id}，可用模板：{'、'.join(sorted(self._templates))}",
                detail={"template_id": template_id, "available": sorted(self._templates)},
            )
        return template

    def ids(self) -> list[str]:
        return list(self._templates)


    def size_of(self, template_id: str) -> tuple[int, int]:
        tpl = self.get(template_id)
        return tpl.width, tpl.height
