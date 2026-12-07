"""虚构测试数据。全部为编造内容，不含任何真实个人或企业信息。

每条金句都标注了 expected_lines：脚本断言 4 个模板下渲染出的行数。
1/2/3 行的文案在 4 个模板上都稳定落在同样的行数（已实测，见 evidence/）。
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class SeedQuote:
    """一条虚构金句。"""

    key: str
    text: str
    speaker_name: str
    speaker_title: str
    program_ref: str
    review_status: str
    expected_lines: int


# 说明：说话人、节目名均为虚构；不含任何真实个人或企业信息。
SEED_QUOTES: tuple[SeedQuote, ...] = (
    SeedQuote(
        key="line-1",
        text="把复杂留给自己。",
        speaker_name="林一舟",
        speaker_title="运营合伙人（虚构）",
        program_ref="show-alpha",
        review_status="approved",
        expected_lines=1,
    ),
    SeedQuote(
        key="line-2",
        text="把简单留给客户，把复杂留给自己。",
        speaker_name="沈未央",
        speaker_title="产业研究主管（虚构）",
        program_ref="show-alpha",
        review_status="approved",
        expected_lines=2,
    ),
    SeedQuote(
        key="line-3",
        text="客户的沉默不是认可，它往往只是说明：你还没有给出一个值得对方立刻换掉你的理由。",
        speaker_name="顾北桥",
        speaker_title="招商负责人（虚构）",
        program_ref="show-beta",
        review_status="approved",
        expected_lines=3,
    ),
    SeedQuote(
        key="draft-pending",
        text="先跑通，再放大。",
        speaker_name="方寸",
        speaker_title="产品负责人（虚构）",
        program_ref="show-beta",
        review_status="pending",
        expected_lines=1,
    ),
    SeedQuote(
        key="too-long",
        text=(
            "当一个团队把内部流程的复杂度当成能力，把每一次返工都解释成客户理解成本的时候，"
            "他们往往会在下一轮增长到来之前先耗尽自己的现金流和信任；而真正有效的做法，"
            "恰恰是把那些看不见的重复劳动交给系统去消化，让人重新回到最有价值的那部分判断上来。"
        ),
        speaker_name="温叙",
        speaker_title="交付负责人（虚构）",
        program_ref="show-gamma",
        review_status="approved",
        expected_lines=0,
    ),
)


def org_id() -> uuid.UUID:
    """固定的虚构 org_id（可重复，便于幂等重建）。"""
    return uuid.UUID("11111111-1111-4111-8111-111111111111")


def site_id() -> uuid.UUID:
    return uuid.UUID("22222222-2222-4222-8222-222222222222")


def actor_id() -> uuid.UUID:
    return uuid.UUID("33333333-3333-4333-8333-333333333333")
