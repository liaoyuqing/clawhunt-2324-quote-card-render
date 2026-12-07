"""AC3：排不下 3 行返回 422 TEXT_TOO_LONG。"""
from __future__ import annotations

import pytest

from app.errors import TextTooLongError
from app.services.layout import plan_layout
from app.services.renderer import _measure_for
from app.services.templates import TEMPLATE_IDS

TOO_LONG = (
    "当一个团队把内部流程的复杂度当成能力，把每一次返工都解释成客户理解成本的时候，"
    "他们往往会在下一轮增长到来之前先耗尽自己的现金流和信任；而真正有效的做法，"
    "恰恰是把那些看不见的重复劳动交给系统去消化，让人重新回到最有价值的那部分判断上来。"
)


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_长句抛出TEXT_TOO_LONG(renderer, registry, template_id):
    template = registry.get(template_id)
    with pytest.raises(TextTooLongError) as exc:
        plan_layout(TOO_LONG, template, _measure_for(renderer._regular))
    assert exc.value.code == "TEXT_TOO_LONG"
    assert exc.value.status_code == 422
    assert exc.value.detail["max_lines"] == 3
    assert exc.value.detail["required_lines"] > 3


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_渲染长句也抛出TEXT_TOO_LONG(renderer, registry, template_id):
    template = registry.get(template_id)
    with pytest.raises(TextTooLongError) as exc:
        renderer.render(
            template=template,
            quote_text=TOO_LONG,
            speaker_name="温叙",
            speaker_title="交付负责人（虚构）",
            program_ref="show-gamma",
            output_id="test-output",
            mode="final",
        )
    assert exc.value.code == "TEXT_TOO_LONG"


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_恰好三行可以排下(renderer, registry, template_id):
    template = registry.get(template_id)
    text = "客户的沉默不是认可，它往往只是说明：你还没有给出一个值得对方立刻换掉你的理由。"
    layout = plan_layout(text, template, _measure_for(renderer._regular))
    assert layout.line_count == 3


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_一行短句可以排下(renderer, registry, template_id):
    template = registry.get(template_id)
    layout = plan_layout("先跑通，再放大。", template, _measure_for(renderer._regular))
    assert layout.line_count == 1
