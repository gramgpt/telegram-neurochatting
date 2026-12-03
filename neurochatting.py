"""НейроЧаттинг в Telegram через API GramGPT — только stdlib, по умолчанию dry run.

    export GRAMGPT_API_KEY=ggk_live_...             # панель → Настройки → API-ключи
    python neurochatting.py                         # список готовых настроек
    python neurochatting.py interval 101 102        # dry run на аккаунтах 101, 102
    python neurochatting.py interval 101 102 --launch

Сначала замените @your_… и слова-примеры на свои. Каждая настройка — тело
POST /api/v1/tools/<tool>/, все поля конфига — в документации:
https://gramgpt.io/api/v1/docs/?lang=ru
"""

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

# name: (tool, payload without account_ids, what it does)
EXAMPLES = {
    # Охват: отвечает примерно каждому десятому, только в чатах, где аккаунт
    # уже состоит (вступите заранее, запускайте на следующий день).
    "interval": ("launch_neuro_chatting", {
        "chats": ["@your_target_chat"],
        "config": {
            "reaction_mode": "interval",
            "reply_probability": 0.1,
            "only_joined_chats": True,
            "custom_send_delay_min": 42,
            "custom_send_delay_max": 78,
            "enable_safety_limits": True,
            "max_messages_per_hour": 10,
            "accountProtectionEnabled": True,
            "accountProtectionLevel": "balanced",
            # "ai_prompt_id": <id из GET /api/v1/prompts/>,
        },
    }, "интервальный режим: ~каждое 10-е сообщение, без вступлений, ≤10 сообщений в час на аккаунт"),

    # Спрос: отвечает только на сообщения с ключевыми словами (+ близкие по теме).
    "triggers": ("launch_neuro_chatting", {
        "chats": ["@your_target_chat", "@your_other_chat"],
        "config": {
            "reaction_mode": "keywords",
            "keywords": ["кто сделает сайт", "нужен дизайнер", "посоветуйте таргетолога"],
            "theme_matching_enabled": True,
            "only_joined_chats": True,
            "accountProtectionEnabled": True,
            # "ai_prompt_id": <id из GET /api/v1/prompts/>,
        },
    }, "режим по триггерам: ответ только на сообщения с ключевыми словами"),

    # Как «interval», но ИИ иногда упоминает ваш продукт (15% ответов — по умолчанию).
    "promo": ("launch_neuro_chatting", {
        "chats": ["@your_target_chat"],
        "config": {
            "reaction_mode": "interval",
            "reply_probability": 0.1,
            "only_joined_chats": True,
            "promotion_enabled": True,
            "promotion_product_name": "Your Product",
            "promotion_product_description": "что это и чем полезно, одной фразой",
            "promotion_mention_probability": 0.15,
        },
    }, "интервальный режим + мягкое упоминание продукта в части ответов"),

    # Мониторинг: в чат не пишет ничего, совпадения приходят вебхуком keyword.matched.
    "watch": ("launch_neuro_chatting", {
        "chats": ["@your_target_chat"],
        "config": {
            "reaction_mode": "keywords",
            "keywords": ["купить usdt", "обменять крипту"],
            "keyword_alert_only": True,
            "theme_matching_enabled": False,
        },
    }, "слежка за ключевыми словами: ничего не пишет, шлёт вебхук keyword.matched"),
}


def call(tool, payload, key):
    req = urllib.request.Request(
        f"https://gramgpt.io/api/v1/tools/{tool}/",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Idempotency-Key": str(uuid.uuid4()),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2 or args[0] not in EXAMPLES:
        for name, (tool, _, what) in EXAMPLES.items():
            print(f"{name:10} {tool:24} {what}")
        sys.exit(0 if not args else 1)
    key = os.environ.get("GRAMGPT_API_KEY") or sys.exit("set GRAMGPT_API_KEY=ggk_live_...")
    tool, payload, _ = EXAMPLES[args[0]]
    body = {**payload, "account_ids": [int(a) for a in args[1:]],
            "dry_run": "--launch" not in sys.argv, "skip_unavailable": True}
    print(json.dumps(call(tool, body, key), ensure_ascii=False, indent=2))
