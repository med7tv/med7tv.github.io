#!/usr/bin/env python3
"""The site's fixed numbers, in one place, for the build to read.

Source: دفتر قواعد موجة 7، النسخة 1 · 16 دجنبر 2026، القسم 4 (السيت), which main wrote
from what this build actually does. Every value here is a decision, not a description:
if the CSS or the build drifts from a number, check_rules.py fails the build instead of
the number quietly changing.

Two limits are deliberately absent, because they were never decided: no maximum
headline length and no maximum standfirst length. Do not invent them here; when Drissi
gives numbers, they are added here first and the check follows.
"""

# article typography, from style.css
ARTICLE_H1_PX = 40
ARTICLE_H1_LINE_HEIGHT = 1.4
ARTICLE_H1_PX_NARROW = 28          # at and below 820px
BODY_PX = 19
BODY_LINE_HEIGHT = 2
BODY_PX_NARROW = 17                # at and below 820px
STANDFIRST_PX = 19
STANDFIRST_COLOUR = '#5B6573'
KICKER_PX = 13
KICKER_COLOUR = '#5B6573'
BADGE_PX = 12                      # the section label on the picture
BADGE_BG = '#1543BB'
BADGE_FG = '#FFFFFF'
NARROW_BREAKPOINT_PX = 820

# the picture panel
PICTURE_PANEL_MIN_HEIGHT_PX = 300
PICTURE_PANEL_WIDTH_DESKTOP_PX = 760
PICTURE_PANEL_WIDTH_MOBILE_PX = 350
MIN_PICTURE_FILE_WIDTH_PX = 760    # below this the render is capped, never upscaled

# the sticky bar: top:64px is where it sits once shown (56px on mobile);
# it is shown after the page has scrolled past STICKY_SHOW_AFTER_SCROLL_PX
STICKY_TOP_PX = 64
STICKY_TOP_PX_MOBILE = 56
STICKY_SHOW_AFTER_SCROLL_PX = 420
STICKY_FONT_PX = 14

# words
ILLUSTRATIVE_LINE = 'الصورة من أرشيف، وليست من الحدث'
FORBIDDEN_LABEL = 'صورة توضيحية'   # fails the build
CREDIT_UNDER_PICTURE = False        # rights live on credits.html, never on the picture

# the checks every article passes before it is uploaded
PRE_PUBLISH_CHECKS = [
    '.build/article_schema.py',
    '.build/check_content.py',
    '.build/check_audio_map.py',
    '.build/check_rules.py',
    '.build/check_topics.py',
    '.build/check_safe.py',
    '.build/check_structured.py',
    '.build/check_links.py',
    '.build/check_clips_agree.py',
    '.build/check_brief.py',
    '.build/check_leads.py',
    '.build/check_variants.py',
    # main, 1 Jan 2027 (10:52): a story page stamped on or after 2 Jan with no record in
    # .build/articles/ fails the publish. The old tail stays green; new debt cannot start.
    '.build/check_record_present.py',
]
# these run against the live host, after the upload
POST_UPLOAD_CHECKS = ['.build/check_assets.py', '.build/check_missing_assets.py',
                       '.build/check_deploy.py', '.build/check_render.py',
                       # main, 1 Jan 2027 (11:24): every image the page names must answer 200
                       # as an image on the host before the page is called published. Drissi
                       # found eight pages of broken cards an hour after we pushed them.
                       '.build/check_page_images.py']
