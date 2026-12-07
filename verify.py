#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify Dr.core's homepage, two store LPs and shared sample voice articles."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import re
import argparse
import xml.etree.ElementTree as ET
from recovery_sections import trial_offer, trial_schedule

ROOT = Path(__file__).resolve().parent / 'dist'
PAGE = ROOT / 'index.html'
HERO_PHOTO = ROOT / 'assets/recovery-hero-portrait.jpg'
HERO_LOGO = ROOT / 'assets/logo-transparent.svg'
GTM_CONTAINER_ID = 'GTM-TJ8DFDN6'
RESERVATION_URLS = {
    'all': 'https://reserve.quick-reserve.com/core?view=eyJzdG9yZXMiOlt7ImlkIjozNDEsImNvdXJzZUlkcyI6WzM2ODddfSx7ImlkIjoyMzEsImNvdXJzZUlkcyI6WzM2ODhdfV0sInZlcnNpb24iOjJ9',
    'voice': 'https://reserve.quick-reserve.com/core?view=eyJzdG9yZXMiOlt7ImlkIjozNDEsImNvdXJzZUlkcyI6WzM2ODddfSx7ImlkIjoyMzEsImNvdXJzZUlkcyI6WzM2ODhdfV0sInZlcnNpb24iOjJ9',
    'tsukishima': 'https://reserve.quick-reserve.com/core?view=eyJzdG9yZXMiOlt7ImlkIjoyMzEsImNvdXJzZUlkcyI6WzM2ODhdfV0sInZlcnNpb24iOjJ9&eid=BCTdPHym9alAmRD0QmzFYLFSsB9wgHx8',
    'motoyawata': 'https://reserve.quick-reserve.com/core?view=eyJzdG9yZXMiOlt7ImlkIjozNDEsImNvdXJzZUlkcyI6WzM2ODddfV0sInZlcnNpb24iOjJ9',
}
STORE_IDS = ('tsukishima', 'motoyawata')
STORE_PROFILES = {
    'tsukishima': {
        'name': '月島店', 'address': '東京都中央区佃2-5-13',
        'building': 'スカイコートパレス月島102', 'station': '月島駅',
        'minutes': '3', 'photo': 'assets/studio-tsukishima.png',
    },
    'motoyawata': {
        'name': '本八幡店', 'address': '千葉県市川市八幡3丁目1-1',
        'building': 'プレジデントビル3F', 'station': '本八幡駅',
        'minutes': '2', 'photo': 'assets/studio-motoyawata.png',
    },
}
VOICE_IDS = ('a', 'd', 'c')
VOICE_PROFILES = {
    'a': ('Aさん', '50代女性', 'デスクワーク', '肩こり・疲労感'),
    'd': ('Dさん', '40代男性', '会社員・ゴルフ愛好家', 'ゴルフをもっと楽しめる身体へ'),
    'c': ('Cさん', '50代女性', '主婦', '姿勢・歩きやすさ'),
}
VOICE_RESULTS_NOTE = '※個人の感想です。感じ方や変化には個人差があります。'
PAYG_OPTIONS = (
    ('daytime_price', '平日10:00〜15:00'),
    ('regular_price', '全営業時間（平日・土日祝）'),
)
TRAINER_PROFILES = (
    ('takakura', '高倉トレーナー'),
    ('yoshioka', '吉岡トレーナー'),
    ('yoshinaga', '吉永トレーナー'),
    ('kuboki', '久保木トレーナー'),
)
CONCERN_CARDS = (
    ('shoulder-back.svg', ('肩・腰の重さ', 'が気になる')),
    ('desk-posture.svg', ('座りっぱなしで', '身体が固まる')),
    ('standing-rounded-posture.svg', ('姿勢が', '気になる')),
    ('seated-flexibility.svg', ('身体が硬く', '伸ばしにくい')),
    ('golf-mobility.svg', ('スポーツで', '動きづらい')),
)
SECTION_ORDER = (
    'top', 'concerns', 'message', 'method', 'daytime', 'first-visit', 'voices',
    'trainers', 'price', 'faq', 'locations', 'trial',
)
HOME_COPY = {
    'top': (
        'コアストレッチでしなやかに動ける身体へ',
        '器具に支えられながら、自分では届かないところまで。30分のマンツーマンコアストレッチ',
        '完全予約制マンツーマン',
        '30分だから通いやすい',
        '平日10〜15時1回4,750円〜',
        '※平日デイタイムプラン・月8回の場合',
    ),
    'concerns': (
        '最近こんなお悩みはありませんか？',
        *(''.join(lines) for _, lines in CONCERN_CARDS),
    ),
    'daytime': (
        '平日昼の30分を、自分のために。',
        '在宅ワークの昼休みに', '平日休みの日に', '家事の合間に30分',
        '平日10:00〜15:00なら、日常のすき間に通いやすいデイタイムプランをご利用いただけます。',
    ),
    'message': (
        'Dr.coreは',
        'カラダの緊張をほどき、軽やかに動けるように導きます',
    ),
    'method': (
        '通常プラン・1回30分',
        '30分で、全身を心地よくDr.coreのアプローチ',
        'プロが導く、最適なストレッチ',
        '身体の状態や柔軟性に合わせて、専門トレーナーがマンツーマンでサポート。自分では伸ばしにくい部分まで、一人ひとりに合わせて丁寧にアプローチします。',
        '器具に身体を預けて、ラクに深く伸ばす',
        'TRXなどの器具に身体を支えてもらい、自分の体重を使ってゆっくり伸ばします。トレーナーが角度や体重のかけ方を調整し、無理なく心地よく伸ばせるようサポートします。',
        '伸ばすだけじゃない。動きやすい身体へ。',
        'ただ受けるだけではなく、自分自身のバランス機能も活用しながらストレッチ。柔軟性だけでなく身体の動かしやすさも高め、継続することで元の硬さに戻りにくい、軽やかに動ける身体を目指します。',
    ),
    'first-visit': (
        'まずは一度、カラダの変化を感じてみませんか？',
        'あなたに合ったストレッチを、初回体験で。',
        '今のカラダを一緒にチェック',
        '気になる悩みを伺い、姿勢や動かしやすさを確認します。',
        'カラダに合わせて、無理なく伸ばす',
        'トレーナーのサポートで、一人ひとりに合ったストレッチを体験します。',
        '目標と生活に合う通い方をご案内',
        'どうなりたいか、どれくらい通えるかを伺い、続けやすいプランをご提案します。',
    ),
    'trainers': (
        'Dr.coreのトレーナー紹介',
        '経験豊富なトレーナーが、お客様の体をサポートします。',
    ),
    'price': (
        '平日昼なら、1回4,750円〜',
        '※平日10:00〜15:00・月8回の場合',
        '1回30分だから、気軽に通えて継続しやすい',
        '平日デイタイムプラン平日10:00〜15:00',
        'レギュラープラン全営業時間（平日・土日祝）',
    ),
}
VOID_TAGS = {
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
    'meta', 'param', 'source', 'track', 'wbr',
}


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.assets = []
        self.controls = []
        self.h1 = 0
        self.text = []
        self.display_text = []
        self.regions = {}
        self.stack = []
        self.elements = []
        self.anchors = []
        self.metadata = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        region = attrs.get('id')
        if region:
            self.ids.append(region)
            self.regions.setdefault(region, [])
        if tag == 'h1':
            self.h1 += 1
        if tag == 'a':
            self.links.append(attrs.get('href', ''))
        if tag == 'meta' and attrs.get('name'):
            self.metadata[attrs['name'].lower()] = attrs.get('content', '')
        if tag == 'meta' and attrs.get('property'):
            self.metadata[attrs['property'].lower()] = attrs.get('content', '')
        if attrs.get('aria-controls'):
            self.controls.extend(attrs['aria-controls'].split())
        if tag in {'img', 'script', 'source'} and attrs.get('src'):
            self.assets.append(attrs['src'])
        if tag in {'img', 'source'} and attrs.get('srcset'):
            # A data URL is self-contained; its commas are not candidate separators.
            if not attrs['srcset'].strip().startswith('data:'):
                self.assets.extend(item.strip().split()[0]
                                   for item in attrs['srcset'].split(',') if item.strip())
        if tag == 'link' and attrs.get('href'):
            self.assets.append(attrs['href'])
        element = {'tag': tag, 'attrs': attrs, 'text': [], 'all_text': [],
                   'parent': self.stack[-1] if self.stack else None}
        self.elements.append(element)
        if tag == 'a':
            self.anchors.append(element)
        if tag not in VOID_TAGS:
            self.stack.append(element)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        for element in self.stack:
            element['all_text'].append(data)
        if any(element['tag'] in {'script', 'style'} for element in self.stack):
            return
        self.display_text.append(data)
        if any(element['attrs'].get('aria-hidden') == 'true' for element in self.stack):
            return
        self.text.append(data)
        for element in self.stack:
            element['text'].append(data)
            region = element['attrs'].get('id')
            if region:
                self.regions[region].append(data)


def compact(parts):
    return re.sub(r'\s+', '', ''.join(parts))


def local_path(reference, referring_file):
    parsed = urlparse(reference)
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    destination = ((ROOT / path.lstrip('/')) if path.startswith('/')
                   else referring_file.parent / path) if path else referring_file
    destination = destination.resolve()
    assert destination.is_relative_to(ROOT), f'Reference leaves dist: {reference}'
    if destination.is_dir():
        destination /= 'index.html'
    return destination


def check_asset(reference, referring_file, visited):
    destination = local_path(reference, referring_file)
    if destination is None:
        return
    assert destination.is_file(), f'Missing asset in {referring_file.name}: {reference}'
    if destination.suffix.lower() != '.css' or destination in visited:
        return
    visited.add(destination)
    css = destination.read_text(encoding='utf-8')
    references = re.findall(r'url\(\s*[\'"]?([^\'"\)]+)[\'"]?\s*\)', css)
    references += re.findall(r'@import\s+[\'"]([^\'"]+)[\'"]', css)
    for nested in references:
        check_asset(nested.strip(), destination, visited)


def has_amount(text, amount):
    digits = f'{amount:,}'
    return bool(re.search(rf'(?<![\d,])(?:{re.escape(digits)}|{amount})(?![\d,])', text))


def has_class(element, name):
    return name in element['attrs'].get('class', '').split()


def is_within(element, ancestor):
    while element is not None:
        if element is ancestor:
            return True
        element = element['parent']
    return False


def load_stores():
    source = ROOT.parent / 'data/recovery-stores.json'
    assert source.is_file(), 'Missing shared Recovery store data.'
    stores = json.loads(source.read_text(encoding='utf-8'))
    assert isinstance(stores, list) and tuple(store['slug'] for store in stores) == STORE_IDS, \
        'Recovery store data must contain the corresponding Tsukishima and Motoyawata stores.'
    for store in stores:
        slug = store['slug']
        for field, expected in STORE_PROFILES[slug].items():
            assert compact([str(store[field])]) == compact([expected]), \
                f'Recovery store {slug} has the wrong {field}.'
        assert store['reserve'] == RESERVATION_URLS[slug], \
            f'Recovery store {slug} must use its user-supplied Recovery reservation URL.'
        parsed = urlparse(store['reserve'])
        assert parsed.scheme == 'https' and parsed.netloc == 'reserve.quick-reserve.com', \
            f'Recovery store {slug} needs its approved HTTPS reservation URL.'
    return stores


def check_gtm(scan, page, source):
    container_pattern = r'\bGTM-[A-Z0-9]+\b'
    for name in ('gtm-head.html', 'gtm-body.html'):
        partial = ROOT.parent / 'templates/partials' / name
        assert partial.is_file(), f'Missing shared GTM partial: {name}.'
        assert re.findall(container_pattern, partial.read_text(encoding='utf-8'), re.I) == [GTM_CONTAINER_ID], \
            f'{name} must contain the approved GTM container ID exactly once, without other IDs.'
    assert re.findall(container_pattern, source, re.I) == [GTM_CONTAINER_ID, GTM_CONTAINER_ID], \
        f'{page.relative_to(ROOT)} must contain one GTM head loader and one body fallback, using the approved ID only.'
    heads = [element for element in scan.elements if element['tag'] == 'head']
    bodies = [element for element in scan.elements if element['tag'] == 'body']
    assert len(heads) == len(bodies) == 1, 'GTM requires one document head and body.'
    head_children = [element for element in scan.elements if element['parent'] is heads[0]]
    loaders = [element for element in scan.elements if element['tag'] == 'script'
               and ('googletagmanager.com/gtm.js' in ''.join(element['all_text']) + element['attrs'].get('src', '')
                    or re.search(container_pattern, ''.join(element['all_text']), re.I))]
    assert len(loaders) == 1 and loaders[0]['parent'] is heads[0] and not loaders[0]['attrs'].get('src'), \
        'Install exactly one inline GTM loader inside the head.'
    loader_code = ''.join(loaders[0]['all_text'])
    assert all(token in loader_code for token in
               (GTM_CONTAINER_ID, 'dataLayer', 'gtm.start', 'gtm.js', 'https://www.googletagmanager.com/gtm.js?id=')) \
        and re.search(r'\.async\s*=\s*true', loader_code), 'Keep the standard asynchronous GTM dataLayer loader.'
    click_policy = re.search(r"""['"]gtm\.blocklist['"]\s*:\s*\[\s*['"]lcl['"]\s*\]""", loader_code)
    assert click_policy and click_policy.start() < loader_code.index("'gtm.start'"), \
        'Block the shared link-click conversion trigger before GTM starts on Recovery pages.'
    assert len(head_children) >= 2 and head_children[0]['tag'] == 'meta' \
        and head_children[0]['attrs'].get('charset', '').lower() == 'utf-8' \
        and head_children[1] is loaders[0], 'Place the GTM head loader immediately after the charset meta.'
    frames = [element for element in scan.elements if element['tag'] == 'iframe'
              and 'googletagmanager.com' in element['attrs'].get('src', '').lower()]
    assert len(frames) == 1, 'Install exactly one GTM noscript iframe.'
    frame = frames[0]
    fallback = frame['parent']
    body_children = [element for element in scan.elements if element['parent'] is bodies[0]]
    assert fallback is not None and fallback['tag'] == 'noscript' and fallback['parent'] is bodies[0] \
        and body_children and body_children[0] is fallback, 'Place the GTM noscript fallback first inside body.'
    style = dict(declaration.split(':', 1)
                 for declaration in re.sub(r'\s+', '', frame['attrs'].get('style', '')).lower().split(';')
                 if ':' in declaration)
    assert frame['attrs'].get('src') == f'https://www.googletagmanager.com/ns.html?id={GTM_CONTAINER_ID}' \
        and frame['attrs'].get('height') == frame['attrs'].get('width') == '0' \
        and frame['attrs'].get('title') == 'Google Tag Manager' \
        and style.get('display') == 'none' and style.get('visibility') == 'hidden', \
        'Keep the standard hidden GTM iframe, its approved ID and accessible title.'
    assert not re.search(r'clarity\.ms/tag', source, re.I), 'Do not add a separate Clarity tracking script.'


def check_page(page):
    assert page.is_file(), f'Build {page.relative_to(ROOT)} before verification.'
    source = page.read_text(encoding='utf-8')
    scan = Scan()
    scan.feed(source)
    assert scan.h1 == 1, f'{page.name}: expected one h1; found {scan.h1}.'
    duplicates = [name for name, count in Counter(scan.ids).items() if count > 1]
    assert not duplicates, f'Duplicate IDs: {duplicates}'
    assert set(scan.controls).issubset(scan.ids), 'An aria-controls target is missing.'
    bodies = [element for element in scan.elements if element['tag'] == 'body']
    assert len(bodies) == 1 and bodies[0]['attrs'].get('data-program') == 'Recovery', \
        f'{page.relative_to(ROOT)} must be a Recovery page.'
    check_gtm(scan, page, source)

    visited_css = set()
    for reference in scan.assets:
        check_asset(reference, page, visited_css)

    approved_reservations = set(RESERVATION_URLS.values())
    reservation_scope = bodies[0]['attrs'].get('data-store', 'voice')
    assert reservation_scope in RESERVATION_URLS, 'The page has an unknown reservation store identity.'
    expected_reservation = RESERVATION_URLS[reservation_scope]
    for anchor in scan.anchors:
        reference = anchor['attrs'].get('href', '')
        assert reference.strip(), 'An anchor has an empty href.'
        parsed = urlparse(reference)
        if 'quick-reserve' in parsed.netloc.lower() or 'data-reservation' in anchor['attrs']:
            assert reference in approved_reservations, f'Unapproved reservation URL: {reference}'
            assert reference == expected_reservation, \
                f'{page.relative_to(ROOT)} mixes another page\'s reservation destination.'
            assert anchor['attrs'].get('target') == '_blank' \
                and 'noopener' in anchor['attrs'].get('rel', '').split() \
                and 'data-reservation' in anchor['attrs'], \
                'External reservation links must retain target="_blank", rel="noopener" and data-reservation.'
        destination = local_path(reference, page)
        if destination is None:
            continue
        assert destination.is_file(), f'Missing local link target: {reference}'
        if parsed.fragment:
            target = scan
            if destination != page:
                target = Scan()
                target.feed(destination.read_text(encoding='utf-8'))
            assert unquote(parsed.fragment) in target.ids, f'Missing anchor target: {reference}'

    assert not re.search(r'先着5名|永続割引|ペア割|U18|綺麗に痩せて|PRE.?OPEN|プレオープン|先行登録',
                         compact(scan.text), re.I), 'Inherited adult campaign copy remains.'
    naming_text = ''.join(scan.text) + ''.join(scan.metadata.values()) + ''.join(
        element['attrs'].get(field, '') for element in scan.elements for field in ('alt', 'aria-label', 'title')
    )
    assert not re.search(r'ペアストレッチ|自重ストレッチ|リカバリーストレッチ|ストレッチ専門プラン|パーソナルストレッチ', naming_text), \
        'Use the unified Japanese service name コアストレッチ.'
    # Publication URLs and asset paths retain their compatibility identifiers.
    # Check rendered copy (including aria-hidden copy), readable metadata and
    # accessible labels without rejecting those technical URL values.
    metadata_urls = {
        'og:url', 'og:image', 'og:image:url', 'og:image:secure_url',
        'og:video', 'og:video:url', 'og:video:secure_url',
        'og:audio', 'og:audio:url', 'og:audio:secure_url',
        'twitter:url', 'twitter:image', 'twitter:image:src',
    }
    brand_text = ''.join(scan.display_text) + ''.join(
        value for name, value in scan.metadata.items() if name not in metadata_urls
    ) + ''.join(
        element['attrs'].get(field, '') for element in scan.elements
        for field in ('alt', 'aria-label', 'aria-description', 'aria-placeholder',
                      'aria-roledescription', 'aria-valuetext', 'title', 'placeholder', 'label')
    )
    assert not re.search(r'recovery', brand_text, re.I), \
        f'{page.relative_to(ROOT)} must use Dr.core in public copy, metadata and accessible labels.'
    assert not re.search(r'\{\{[A-Z_]+\}\}', page.read_text(encoding='utf-8')), \
        f'Unexpanded template marker in {page.relative_to(ROOT)}.'
    return scan


def check_home(scan, page=PAGE, store=None):
    section_order = list(SECTION_ORDER)
    if store:
        section_order.insert(section_order.index('locations'), 'access')
    required_ids = set(section_order)
    assert required_ids.issubset(scan.ids), f'Missing sections: {required_ids - set(scan.ids)}'
    assert [scan.ids.index(region) for region in section_order] == sorted(
        scan.ids.index(region) for region in section_order
    ), 'The homepage sections are not in the supplied reading order.'
    assert 'purposes' not in scan.ids and not any(has_class(element, 'purpose-card')
                                                for element in scan.elements), \
        'Remove the customer-purpose section as requested.'
    text = compact(scan.text)
    assert 'Dr.core' in text and 'TRX' in text, 'Dr.core / TRX identity is missing.'
    for region, phrases in HOME_COPY.items():
        section_text = compact(scan.regions[region])
        for phrase in phrases:
            assert compact([phrase]) in section_text, f'Missing supplied copy in #{region}: {phrase}'
    heading = next(element for element in scan.elements if element['tag'] == 'h1')
    assert compact(heading['text']) == compact([HOME_COPY['top'][0]]), 'The main headline differs from supplied copy.'
    hero_lines = [element for element in scan.elements
                  if element['tag'] == 'span' and has_class(element, 'hero-title-line')
                  and is_within(element, heading)]
    assert [compact(element['text']) for element in hero_lines] == [
        'コアストレッチで', 'しなやかに動ける身体へ'
    ], 'The main headline must preserve its two explicit, punctuation-free lines.'
    point_lists = [element for element in scan.elements
                   if has_class(element, 'hero-points')]
    assert len(point_lists) == 1, 'Expected one hero feature list.'
    points = [element for element in scan.elements if element['tag'] == 'li'
              and element['parent'] is point_lists[0]]
    assert len(points) == 3, 'Expected three hero features.'
    for element, phrase in zip(points, HOME_COPY['top'][2:5]):
        assert compact([phrase]) in compact(element['text']), f'Missing hero feature: {phrase}'
    assert HOME_COPY['top'][5] in compact(points[2]['text']), \
        'The monthly-eight-session condition must stay with the third hero price feature.'
    hero = next(element for element in scan.elements if element['attrs'].get('id') == 'top')
    visuals = [element for element in scan.elements
               if has_class(element, 'hero-visual') and is_within(element, hero)]
    details = [element for element in scan.elements
               if has_class(element, 'hero-details') and is_within(element, hero)]
    assert len(visuals) == len(details) == 1 \
        and visuals[0]['parent'] is hero and details[0]['parent'] is hero, \
        'The hero must separate its first-screen visual from its following detail block.'
    copies = [element for element in scan.elements if has_class(element, 'hero-copy')]
    photos = [element for element in scan.elements if has_class(element, 'hero-photo')]
    assert len(copies) == len(photos) == 1 and is_within(copies[0], visuals[0]) \
        and is_within(photos[0], visuals[0]) and is_within(heading, copies[0]), \
        'The hero visual must retain its headline copy and one photo.'
    leads = [element for element in scan.elements if has_class(element, 'hero-lead')]
    assert len(leads) == 1 and is_within(leads[0], copies[0]) \
        and compact(leads[0]['text']) == HOME_COPY['top'][1], \
        'Keep the existing service explanation with the headline inside the hero visual.'
    images = [element for element in scan.elements
              if element['tag'] == 'img' and is_within(element, photos[0])]
    assert len(images) == 1 \
        and local_path(images[0]['attrs'].get('src', ''), page) == HERO_PHOTO \
        and images[0]['attrs'].get('width') == '1080' and images[0]['attrs'].get('height') == '1920', \
        'Every LP hero must use the supplied 1080×1920 portrait asset.'
    brands = [element for element in scan.elements if has_class(element, 'hero-brand')]
    assert len(brands) == 1 and brands[0]['tag'] == 'div' and brands[0]['parent'] is visuals[0], \
        'Show one unlinked brand directly inside the initial hero visual.'
    brand_images = [element for element in scan.elements
                    if element['tag'] == 'img' and element['parent'] is brands[0]]
    assert len(brand_images) == 1 and brand_images[0]['attrs'].get('alt') == 'Dr.core' \
        and local_path(brand_images[0]['attrs'].get('src', ''), page) == HERO_LOGO \
        and brand_images[0]['attrs'].get('width') == '1691' and brand_images[0]['attrs'].get('height') == '393', \
        'The initial hero logo must retain the local white Dr.core SVG and its intrinsic dimensions.'
    assert not any(is_within(anchor, visuals[0]) for anchor in scan.anchors) \
        and is_within(point_lists[0], details[0]) and not is_within(point_lists[0], visuals[0]), \
        'Keep the hero visual focused on its photo and copy, with all three features below it.'
    assert not any(is_within(anchor, details[0]) for anchor in scan.anchors), \
        'Remove the service-detail link below the three hero features.'
    assert scan.elements.index(visuals[0]) < scan.elements.index(details[0]) \
        and not any(has_class(anchor, 'cta-fixed') and is_within(anchor, hero) for anchor in scan.anchors), \
        'Keep the hero visual before its three features, without a trial CTA inside the hero.'
    concern_lists = [element for element in scan.elements if has_class(element, 'concern-grid')]
    assert len(concern_lists) == 1, 'Expected one concern list.'
    concerns = [element for element in scan.elements if element['tag'] == 'li'
                and element['parent'] is concern_lists[0]]
    assert len(concerns) == len(CONCERN_CARDS), 'Expected five supplied concern cards.'
    concern_titles = [element for element in scan.elements
                      if element['tag'] == 'h2' and has_class(element, 'concern-title')]
    assert len(concern_titles) == 1, 'Expected one concern heading.'
    title_lines = [element for element in scan.elements if element['parent'] is concern_titles[0]]
    assert all(element['tag'] == 'span' for element in title_lines) \
        and [compact(element['text']) for element in title_lines] == [
            '最近こんな', 'お悩みはありませんか？'
        ], 'The concern heading must explicitly group the two supplied mobile lines.'
    assert not any(has_class(element, 'concern-closing') for element in scan.elements), \
        'Remove the concern-closing heading and body block below the five cards.'
    daytime_scenes = [element for element in scan.elements if has_class(element, 'daytime-scenes')]
    assert len(daytime_scenes) == 1, 'Expected one weekday-daytime scene section.'
    daytime = daytime_scenes[0]
    main = next(element for element in scan.elements if element['attrs'].get('id') == 'main')
    concern_section = next(element for element in scan.elements if element['attrs'].get('id') == 'concerns')
    assert daytime['tag'] == 'section' and has_class(daytime, 'section') \
        and daytime['attrs'].get('id') == 'daytime' and daytime['parent'] is main \
        and daytime['attrs'].get('aria-labelledby') == 'daytime-title' \
        and not is_within(daytime, concern_section), \
        'The weekday-daytime section must stand directly within main, outside the gray concern section.'
    main_sections = [element for element in scan.elements
                     if element['tag'] == 'section' and element['parent'] is main]
    assert any(previous['attrs'].get('id') == 'method' and section is daytime
               for previous, section in zip(main_sections, main_sections[1:])), \
        'The independent daytime section must immediately follow the three-strengths section.'
    daytime_contents = [element for element in scan.elements
                        if has_class(element, 'daytime-content') and element['parent'] is daytime]
    assert len(daytime_contents) == 1 and daytime_contents[0]['tag'] == 'div' \
        and has_class(daytime_contents[0], 'wrap'), 'Wrap the independent daytime section content consistently.'
    daytime_headings = [element for element in scan.elements
                        if element['tag'] == 'h2' and is_within(element, daytime_contents[0])]
    assert len(daytime_headings) == 1 and daytime_headings[0]['attrs'].get('id') == 'daytime-title' \
        and compact(daytime_headings[0]['text']) == HOME_COPY['daytime'][0], \
        'The independent daytime section must retain its supplied, labelled h2 heading.'
    daytime_buttons = [anchor for anchor in scan.anchors if is_within(anchor, daytime_scenes[0])]
    assert len(daytime_buttons) == 1 and has_class(daytime_buttons[0], 'daytime-plan-button') \
        and not has_class(daytime_buttons[0], 'text-link') \
        and daytime_buttons[0]['attrs'].get('href') == '#price' \
        and compact(daytime_buttons[0]['text']) == '平日デイタイムプランを見る', \
        'The weekday-daytime block needs its dedicated button and existing pricing route.'
    for index, (concern, (filename, expected_lines)) in enumerate(zip(concerns, CONCERN_CARDS), 1):
        images = [element for element in scan.elements
                  if element['tag'] == 'img' and is_within(element, concern)]
        copies = [element for element in scan.elements
                  if has_class(element, 'concern-copy') and element['parent'] is concern]
        children = [element for element in scan.elements if element['parent'] is concern]
        assert len(images) == len(copies) == 1 and children == [images[0], copies[0]] \
            and copies[0]['tag'] == 'div', f'Concern card {index} must contain only its symbol and title block.'
        image = images[0]
        assert has_class(image, 'concern-symbol') and image['attrs'].get('alt') == '' \
            and image['attrs'].get('aria-hidden') == 'true' \
            and image['attrs'].get('width') == image['attrs'].get('height') == '128' \
            and local_path(image['attrs'].get('src', ''), page) == ROOT / 'assets/concerns' / filename, \
            f'Concern card {index} must use its corresponding decorative 128×128 local SVG.'
        headings = [element for element in scan.elements if element['parent'] is copies[0]]
        assert len(headings) == 1 and headings[0]['tag'] == 'h3' \
            and not any(element['tag'] == 'p' and is_within(element, concern) for element in scan.elements), \
            f'Concern card {index} must omit the previous descriptive paragraph.'
        lines = [element for element in scan.elements if element['parent'] is headings[0]]
        assert all(element['tag'] == 'span' for element in lines) \
            and tuple(compact(element['text']) for element in lines) == expected_lines \
            and compact(concern['text']) == ''.join(expected_lines), \
            f'Concern card {index} must preserve its two supplied title lines without extra copy.'
    strengths = [element for element in scan.elements if has_class(element, 'feature')]
    assert len(strengths) == 3, 'Expected three supplied strength cards.'
    for index, strength in enumerate(strengths):
        for phrase in HOME_COPY['method'][2 + index * 2:4 + index * 2]:
            assert compact([phrase]) in compact(strength['text']), \
                f'Strength card {index + 1} differs from supplied copy: {phrase}'
    method = next(element for element in scan.elements if element['attrs'].get('id') == 'method')
    assert not any(has_class(element, 'next-step') and is_within(element, method)
                   for element in scan.elements), 'Remove the training upsell from the strength section.'
    for region in section_order:
        if region != 'faq':
            assert 'トレーニング' not in compact(scan.regions[region]), \
                f'Training-plan guidance must remain only in the FAQ, not #{region}.'

    check_campaigns(scan, page, store)

    price = compact(scan.regions['price'])
    check_method_heading(scan)
    check_intro(scan)
    check_pricing(scan)
    check_trainers(scan, page)
    check_faq(scan)
    check_store_identity(scan, page, store)
    check_store_navigation(scan, page)
    assert has_amount(text, trial_offer(store)['trial_price']), 'Missing the current first-trial price.'
    assert '入会金' not in price, 'Remove the enrollment-fee announcement from the pricing section.'
    assert not has_amount(price, 33000) and '体験当日のご入会' not in price, \
        'Do not retain the previous enrollment fee or same-day-only restriction.'
    assert '30分' in text and '月額' in price, '30-minute / monthly service terms are missing.'


def check_campaigns(scan, page, store=None):
    common_offer = json.loads((ROOT.parent / 'data/recovery-offer.json').read_text(encoding='utf-8'))
    assert common_offer['trial_price'] == 3000 and common_offer['trial_minutes'] == 60 \
        and common_offer['included'] == '体組成・姿勢診断付き' \
        and common_offer['deadline'] == '2026-12-28' and common_offer['deadline_label'] == '12/28まで' \
        and common_offer['button_label'] == 'ストレッチ体験をWEB予約する' \
        and common_offer.get('reserve') == RESERVATION_URLS['all'] and common_offer.get('web_note') == 'WEB予約簡単30秒', \
        'The shared trial offer must retain its confirmed terms, top-page reservation URL and 30-second web note.'
    offer = trial_offer(store)
    schedule = trial_schedule(store)
    configurations = [element for element in scan.elements if element['attrs'].get('id') == 'trial-offer-schedule']
    schedule_scripts = [element for element in scan.elements
                        if element['tag'] == 'script' and 'recovery-offer.mjs' in element['attrs'].get('src', '')]
    if schedule:
        assert schedule == {
            'switch_at': '2026-11-30T00:00:00+09:00',
            'before': {'trial_price': 1000, 'deadline': '2026-11-30', 'deadline_label': '11/30まで'},
            'after': {'trial_price': 3000, 'deadline': '2026-12-28', 'deadline_label': '12/28まで'},
        }, 'Keep the confirmed Motoyawata campaign transition and Japan time.'
        assert len(configurations) == len(schedule_scripts) == 1 \
            and configurations[0]['attrs'].get('type') == 'application/json' \
            and json.loads(''.join(configurations[0]['all_text'])) == schedule \
            and schedule_scripts[0]['attrs'].get('type') == 'module', 'Load the store campaign schedule once.'
        for field in ('description', 'og:description'):
            assert not re.search(r'[0-9,]+円', scan.metadata.get(field, '')), \
                'Scheduled campaign metadata must stay accurate after the transition.'
    else:
        assert not configurations and not schedule_scripts, 'Only Motoyawata has a scheduled campaign.'
    expected_experience = (
        ('assessment', 'カウンセリング＆身体評価', 15),
        ('stretch', 'ストレッチ', 30),
        ('plan', '改善プラン提案', 15),
    )
    experience = offer.get('experience')
    assert isinstance(experience, list) and all(isinstance(step, dict) for step in experience) \
        and tuple((step.get('id'), step.get('label'), step.get('minutes')) for step in experience) == expected_experience \
        and all(isinstance(step.get('icon'), str) and step['icon'].strip() for step in experience) \
        and sum(step['minutes'] for step in experience) == offer['trial_minutes'], \
        'Trial content must retain its 15/30/15-minute assessment, stretch and improvement-plan sequence and icons.'

    def item(container, class_name):
        matches = [element for element in scan.elements
                   if has_class(element, class_name) and is_within(element, container)]
        assert len(matches) == 1, f'Expected one {class_name} in its campaign component.'
        return matches[0]

    campaign_ctas = [anchor for anchor in scan.anchors if has_class(anchor, 'cta-fixed')]
    cta_positions = ('intro', 'price', 'bottom', 'sticky')
    assert Counter(anchor['attrs'].get('data-position') for anchor in campaign_ctas) == Counter(cta_positions), \
        'Expected one trial CTA in each introduction, pricing, bottom and floating position.'
    expected_route = store['reserve'] if store else offer['reserve']
    header_ctas = [anchor for anchor in scan.anchors if has_class(anchor, 'header-cta')]
    assert len(header_ctas) == 1 and header_ctas[0]['attrs'].get('href') == expected_route, \
        'The header reservation button must link directly to this page\'s Recovery booking URL.'
    mobile_nav = next(element for element in scan.elements if element['attrs'].get('id') == 'mobile-nav')
    mobile_ctas = [anchor for anchor in scan.anchors
                   if is_within(anchor, mobile_nav) and 'data-reservation' in anchor['attrs']]
    assert len(mobile_ctas) == 1 and mobile_ctas[0]['attrs'].get('href') == expected_route \
        and not any(is_within(anchor, mobile_nav) and urlparse(anchor['attrs'].get('href', '')).fragment == 'trial'
                    for anchor in scan.anchors), \
        'The mobile reservation link must directly open this page\'s Recovery booking URL.'
    for anchor in campaign_ctas:
        position = anchor['attrs']['data-position']
        assert anchor['attrs'].get('href') == expected_route, \
            f'Campaign CTA {position} must directly open this page\'s Recovery reservation destination.'
        assert anchor['attrs'].get('target') == '_blank' \
            and 'noopener' in anchor['attrs'].get('rel', '').split() \
            and 'data-reservation' in anchor['attrs'], \
            f'Campaign CTA {position} must retain its external reservation link attributes.'
        assert compact(item(anchor, 'cta-fixed__main')['text']) == offer['button_label'], \
            f'Campaign CTA {position} has the wrong main label.'
        item(anchor, 'cta-fixed__arrow')
        banner = anchor['parent']
        while banner is not None and not has_class(banner, 'campaign-banner'):
            banner = banner['parent']
        assert banner is not None, 'Each trial button must belong to its shared banner.'
        description = item(banner, 'campaign-banner-description')
        assert compact(description['text']) == offer['included'] and not is_within(description, anchor), \
            f'Campaign CTA {position} must retain the diagnosis description outside its button.'
        web_notes = [element for element in scan.elements
                     if has_class(element, 'campaign-web-note') and is_within(element, banner)]
        assert len(web_notes) == (0 if position == 'sticky' else 1) \
            and all(compact(note['text']) == offer['web_note'] for note in web_notes), \
            f'Campaign CTA {position} must show the web note only on full creatives, keeping the floating CTA compact.'
        banner_deadlines = [element for element in scan.elements
                            if element['tag'] == 'time' and is_within(element, banner)]
        assert len(banner_deadlines) == 1, f'Campaign CTA {position} needs exactly one deadline.'
        deadline = banner_deadlines[0]
        creatives = [element for element in scan.elements
                     if has_class(element, 'campaign-creative') and is_within(element, banner)]
        if position == 'sticky':
            assert not creatives, 'The floating CTA must retain its compact layout.'
            top = item(anchor, 'cta-fixed__top')
            duration = item(top, 'cta-fixed__duration')
            price = item(top, 'cta-fixed__price')
            assert is_within(deadline, top) and compact(duration['text']) == '初回60分' \
                and compact(price['text']) == f"{offer['trial_price']:,}円" \
                and scan.elements.index(deadline) < scan.elements.index(duration) < scan.elements.index(price), \
                'The floating CTA top must read deadline, trial duration, then price.'
            continue
        assert len(creatives) == 1 and is_within(anchor, creatives[0]), \
            f'Campaign CTA {position} must belong to one full trial creative.'
        creative = creatives[0]
        assert not any(has_class(element, 'cta-fixed__top') and is_within(element, anchor)
                       for element in scan.elements), 'Full trial creatives need a single reservation button below their content.'
        assert compact(item(creative, 'campaign-headline')['text']) == 'あなたの柔軟性に合わせて、マンツーマン。', \
            'Full trial creatives must retain their supplied headline.'
        offer_block = item(creative, 'campaign-offer')
        price = item(offer_block, 'campaign-offer-price')
        assert is_within(deadline, offer_block) and not is_within(deadline, anchor) \
            and scan.elements.index(deadline) < scan.elements.index(price) \
            and compact(price['text']) == f"初回{offer['trial_price']:,}円キャンペーン実施中", \
            'Full trial creatives must show the confirmed campaign deadline before the first-trial offer.'
        photo = item(creative, 'campaign-photo')
        images = [element for element in scan.elements if element['tag'] == 'img' and is_within(element, photo)]
        assert len(images) == 1 and images[0]['attrs'].get('alt', '').strip(), \
            'Each full trial creative needs one described photo.'
        photo_path = local_path(images[0]['attrs'].get('src', ''), page)
        assert images[0]['attrs'].get('src', '').strip() and photo_path is not None and photo_path.is_file() \
            and photo_path.is_relative_to(ROOT / 'assets') \
            and photo_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp', '.avif'}, \
            'Campaign photos must use nonempty references to existing local photo assets.'
        assert compact(item(creative, 'campaign-duration')['text']) == 'まずは体験！60分', \
            'The full creative duration badge must retain its 60-minute trial copy.'
        experience_block = item(creative, 'campaign-experience')
        headings = [element for element in scan.elements if element['tag'] in {'h2', 'h3', 'h4', 'h5', 'h6'}
                    and is_within(element, experience_block) and compact(element['text']) == '体験内容']
        assert len(headings) == 1, \
            'Label the trial content before its three steps.'
        steps_list = item(experience_block, 'campaign-steps')
        steps = [element for element in scan.elements if element['parent'] is steps_list and element['tag'] == 'li']
        assert steps_list['tag'] == 'ol' and len(steps) == 3 \
            and scan.elements.index(headings[0]) < scan.elements.index(steps_list), \
            'Show three ordered trial-content steps after their heading.'
        for step, supplied in zip(steps, experience):
            assert step['attrs'].get('data-trial-step') == supplied['id'] \
                and step['attrs'].get('data-minutes') == str(supplied['minutes']) \
                and compact(item(step, 'campaign-step-label')['text']) == supplied['label'] \
                and compact(item(step, 'campaign-step-minutes')['text']) == f'{supplied["minutes"]}分', \
                'Each trial-content step must preserve its corresponding label, time and sequence.'
        assert scan.elements.index(steps_list) < scan.elements.index(anchor), \
            'Place the full creative reservation button after the trial-content steps.'
    deadlines = [element for element in scan.elements if element['tag'] == 'time']
    assert len(deadlines) == 4 and all(element['attrs'].get('datetime') == offer['deadline']
                                     and compact(element['text']) == offer['deadline_label'] for element in deadlines), \
        'Show exactly three full-banner deadlines and one floating deadline, using the confirmed campaign date.'
    assert '10/31まで' not in compact(scan.text), 'Remove the previous campaign deadline from the LP.'


def check_method_heading(scan):
    old_session_classes = ('stretch-session', 'session-grid', 'session-card', 'session-step', 'session-lead', 'session-note')
    assert 'session' not in scan.ids and 'session-title' not in scan.ids \
        and not any(has_class(element, name) for element in scan.elements for name in old_session_classes), \
        'Remove the former standalone session section and its cards, lead and note.'
    method = next(element for element in scan.elements if element['attrs'].get('id') == 'method')
    assert method['attrs'].get('aria-labelledby') == 'method-title', \
        'Label the three-approach section with its new method heading.'
    eyebrows = [element for element in scan.elements if has_class(element, 'session-eyebrow')]
    assert len(eyebrows) == 1 and eyebrows[0]['tag'] == 'p' and is_within(eyebrows[0], method) \
        and compact(eyebrows[0]['text']) == HOME_COPY['method'][0], \
        'Keep the regular 30-minute plan label above the three-approach heading.'
    headings = [element for element in scan.elements
                if element['tag'] == 'h2' and is_within(element, method)]
    assert len(headings) == 1 and headings[0]['attrs'].get('id') == 'method-title', \
        'Expected one labelled heading for the existing three approach cards.'
    heading_lines = [element for element in scan.elements if element['parent'] is headings[0]]
    assert all(element['tag'] == 'span' and has_class(element, 'heading-line') for element in heading_lines) \
        and [compact(element['text']) for element in heading_lines] == [
            '30分で、全身を心地よく', 'Dr.coreのアプローチ'
        ] and compact(headings[0]['text']) == HOME_COPY['method'][1], \
        'The three-approach heading must preserve its two explicit supplied lines.'


def check_intro(scan):
    intro_cards = [element for element in scan.elements if has_class(element, 'first-visit-card')]
    assert len(intro_cards) == 3, 'Expected three concise first-visit introduction cards.'
    for index, card in enumerate(intro_cards, 1):
        phrase, description = HOME_COPY['first-visit'][2 * index:2 * index + 2]
        headings = [element for element in scan.elements
                    if element['tag'] == 'h3' and is_within(element, card)]
        numbers = [element for element in scan.elements if has_class(element, 'intro-step') and is_within(element, card)]
        images = [element for element in scan.elements if element['tag'] == 'img' and is_within(element, card)]
        assert len(headings) == 1 and compact(headings[0]['text']) == compact([phrase]), \
            f'First-visit card {index} does not preserve the supplied title.'
        descriptions = [element for element in scan.elements
                        if element['tag'] == 'p' and element['parent'] is card]
        assert len(descriptions) == 1 and compact(descriptions[0]['text']) == compact([description]), \
            f'First-visit card {index} does not preserve the supplied explanation.'
        assert len(numbers) == 1 and compact(numbers[0]['text']) == f'{index:02}' \
            and len(images) == 1, f'First-visit card {index} needs its sequence number and visual.'


def check_pricing(scan):
    data = json.loads((ROOT.parent / 'data/recovery-plans.json').read_text(encoding='utf-8'))
    expected_plans = ((1, 6000), (2, 5250), (4, 5000), (8, 4750))
    assert data['session_minutes'] == 30 and data['enrollment_fee'] == 0, \
        'The supplied session duration or enrollment fee changed.'
    assert data['other_hours_surcharge'] == 1000, 'Other-hours surcharge must be 1,000 yen per session.'
    assert tuple((plan['sessions'], plan['per_session']) for plan in data['plans']) == expected_plans, \
        'The existing plan counts or base per-session rates changed.'
    payg_prices = checked_payg_prices(data)
    assert tuple(payg_prices[field] for field, _ in PAYG_OPTIONS) == (7000, 8000), \
        'Confirmed pay-as-you-go prices must remain 7,000 yen daytime and 8,000 yen regular.'
    groups = [element for element in scan.elements
              if element['tag'] == 'article' and element['attrs'].get('data-rate-plan')]
    assert [element['attrs']['data-rate-plan'] for element in groups] == ['1', '2'], \
        'Display exactly two rate plans, with the weekday plan first.'
    for number, group in enumerate(groups, 1):
        labels = [element for element in scan.elements
                  if has_class(element, 'rate-plan-label') and is_within(element, group)]
        conditions = [element for element in scan.elements
                      if has_class(element, 'rate-plan-condition') and is_within(element, group)]
        name, condition = (
            ('平日デイタイムプラン', '平日10:00〜15:00') if number == 1 else
            ('レギュラープラン', '全営業時間（平日・土日祝）')
        )
        assert len(labels) == 1 and compact(labels[0]['text']) == name \
            and len(conditions) == 1 and compact(conditions[0]['text']) == condition, \
            f'Rate plan {number} must show its corresponding name and time condition.'
        tables = [element for element in scan.elements
                  if element['tag'] == 'table' and is_within(element, group)]
        assert len(tables) == 1, f'Rate plan {number} must have one comparison table.'
        rows = [element for element in scan.elements
                if element['tag'] == 'tr' and is_within(element, tables[0])
                and element['parent']['tag'] == 'tbody']
        assert len(rows) == 5, f'Rate plan {number} must show one pay-as-you-go row followed by all four monthly plans.'
        payg_row = rows[0]
        payg_price = payg_prices[PAYG_OPTIONS[number - 1][0]]
        assert payg_row['attrs'].get('data-payment') == 'pay-as-you-go' \
            and payg_row['attrs'].get('data-per-session') == str(payg_price) \
            and sum(row['attrs'].get('data-payment') == 'pay-as-you-go' for row in rows) == 1, \
            f'Rate plan {number} must begin with its corresponding pay-as-you-go row.'
        payg_cells = [element for element in scan.elements if element['parent'] is payg_row
                      and element['tag'] in {'th', 'td'}]
        assert len(payg_cells) == 3 and payg_cells[0]['tag'] == 'th' \
            and payg_cells[0]['attrs'].get('scope') == 'row' \
            and compact(payg_cells[0]['text']) == '都度払い' and compact(payg_cells[1]['text']) == '-' \
            and compact(payg_cells[2]['text']).replace(',', '') == f'{payg_price}円', \
            f'Rate plan {number} pay-as-you-go must display no monthly charge and exactly {payg_price:,} yen per session.'
        surcharge = 1000 if number == 2 else 0
        for row, plan in zip(rows[1:], data['plans']):
            sessions = plan['sessions']
            per_session = plan['per_session'] + surcharge
            monthly = sessions * per_session
            for field, expected in (('sessions', sessions), ('monthly', monthly), ('per-session', per_session)):
                assert row['attrs'].get(f'data-{field}') == str(expected), \
                    f'Rate plan {number}, {sessions} sessions: incorrect {field}; expected {expected}.'
            cells = [element for element in scan.elements if element['parent'] is row
                     and element['tag'] in {'th', 'td'}]
            assert len(cells) == 3 and cells[0]['tag'] == 'th' \
                and cells[0]['attrs'].get('scope') == 'row', \
                f'Rate plan {number}, {sessions} sessions: expected an accessible row heading and two prices.'
            assert compact([plan['name']]) in compact(cells[0]['text']) \
                and f'月{sessions}回' in compact(cells[0]['text']), \
                f'Rate plan {number}, {sessions} sessions: wrong plan name or session count.'
            for cell, amount, label in ((cells[1], monthly, 'monthly'), (cells[2], per_session, 'per-session')):
                assert compact(cell['text']).replace(',', '') == f'{amount}円', \
                    f'Rate plan {number}, {sessions} sessions: displayed {label} price must be {amount:,} yen.'
            assert not re.search(r'[〜～]', compact(row['text'])), \
                f'Rate plan {number}, {sessions} sessions: remove starting-price marks only from table prices.'
    assert 'enrollment-title' not in scan.ids \
        and not any(has_class(element, name) for element in scan.elements
                    for name in ('enrollment-plan', 'enrollment-base', 'enrollment-free-price', 'enrollment-free-note')), \
        'Remove the standalone enrollment-fee block while retaining its shared data value.'
    assert 'payg-title' not in scan.ids \
        and not any(has_class(element, name) for element in scan.elements
                    for name in ('payg-plan', 'payg-heading', 'payg-options', 'payg-price')), \
        'Show pay-as-you-go pricing only in the table rows, without the former standalone block.'


def checked_payg_prices(data):
    prices = data.get('pay_as_you_go')
    assert isinstance(prices, dict) and all(field in prices for field, _ in PAYG_OPTIONS), \
        'Both pay-as-you-go time bands must exist in the shared price data.'
    for field, _ in PAYG_OPTIONS:
        value = prices[field]
        assert value is None or (type(value) is int and value > 0), \
            f'Pay-as-you-go {field} must be a confirmed positive integer or null while pending.'
    assert prices.get('unconfirmed_price_display') in {None, 'contact_store'}, \
        'Unconfirmed pay-as-you-go prices require the explicit contact_store display mode or remain pending.'
    return prices


def check_trainers(scan, page=PAGE):
    trainers = json.loads((ROOT.parent / 'data/trainers.json').read_text(encoding='utf-8'))
    assert tuple((trainer['id'], trainer['label']) for trainer in trainers) == TRAINER_PROFILES, \
        'Trainer identities or their source-confirmed order changed.'
    cards = [element for element in scan.elements if has_class(element, 'trainer-card')]
    assert tuple(card['attrs'].get('data-trainer-id') for card in cards) == tuple(
        profile[0] for profile in TRAINER_PROFILES
    ), 'Expected the four corresponding trainer cards.'
    for trainer, card in zip(trainers, cards):
        headings = [element for element in scan.elements
                    if element['tag'] == 'h3' and is_within(element, card)]
        images = [element for element in scan.elements
                  if element['tag'] == 'img' and is_within(element, card)]
        assert len(headings) == 1 and compact(headings[0]['text']) == trainer['label'], \
            f'Trainer {trainer["id"]} has the wrong name label.'
        assert len(images) == 1 and local_path(images[0]['attrs'].get('src', ''), page) == ROOT / trainer['photo'], \
            f'Trainer {trainer["id"]} uses the wrong portrait or a remote image.'
        assert images[0]['attrs'].get('alt') == trainer['label'], \
            f'Trainer {trainer["id"]} portrait has the wrong accessible name.'


def check_faq(scan):
    assert not {'flow', 'flow-title'}.intersection(scan.ids) \
        and not any(name.startswith('recovery-flow') for element in scan.elements
                    for name in element['attrs'].get('class', '').split()), \
        'Remove the former five-step experience-flow section while keeping the first-visit cards.'
    assert not any(unquote(urlparse(anchor['attrs'].get('href', '')).fragment) == 'flow'
                   for anchor in scan.anchors), 'Remove navigation links to the deleted flow section.'
    faq = next(element for element in scan.elements if element['attrs'].get('id') == 'faq')
    questions = [element for element in scan.elements if element['tag'] == 'details' and is_within(element, faq)]
    assert len(questions) == 8, 'Expected eight stretch-specific FAQ disclosures.'
    for index, question in enumerate(questions, 1):
        children = [element for element in scan.elements if element['parent'] is question]
        assert children and children[0]['tag'] == 'summary' and compact(children[0]['text']), \
            f'FAQ {index} must start with a native summary for keyboard and screen-reader operation.'
        assert len([element for element in children if element['tag'] == 'summary']) == 1 \
            and any(has_class(element, 'answer') and compact(element['text']) for element in children[1:]), \
            f'FAQ {index} must have one question and a nonempty answer.'
    assert not any('data-store-inquiry' in element['attrs'] for element in scan.elements), \
        'Remove the former clothing and facilities inquiry attributes.'
    public_text = compact(scan.display_text) + compact(scan.metadata.values())
    assert all(compact([phrase]) not in public_text for phrase in (
        '服装は？', '着替えやシャワーはありますか？',
        '普段着でのご利用やレンタルウェアについては、ご予約前にご利用店舗へお問い合わせください。',
        '着替えスペース・シャワーのご利用については、ご予約前にご利用店舗へお問い合わせください。',
    )), 'Remove the two former clothing/facilities questions and inquiry answers.'
    question_text = '体験のときの持ち物は必要ですか？'
    answer_text = 'レンタルウェア・汗ふきシート・ウォーターサーバーをすべて無料でご用意しています。手ぶらでお越しいただけます。'
    amenities = [element for element in scan.elements if 'data-trial-amenities' in element['attrs']]
    assert len(amenities) == 1, 'Show exactly one confirmed trial-amenities answer.'
    answer = amenities[0]
    question = answer['parent']
    question_summaries = [element for element in scan.elements
                          if element['tag'] == 'summary' and element['parent'] is question]
    question_answers = [element for element in scan.elements
                        if element['parent'] is question and element['tag'] != 'summary']
    assert has_class(answer, 'answer') and question['tag'] == 'details' and is_within(answer, faq) \
        and len(question_summaries) == 1 and compact(question_summaries[0]['text']) == question_text \
        and len(question_answers) == 1 and question_answers[0] is answer \
        and compact(answer['all_text']) == answer_text \
        and compact(question['text']) == question_text + answer_text \
        and not any('data-pending-content' in element['attrs'] and is_within(element, answer)
                    for element in scan.elements), \
        'The trial-amenities FAQ must preserve its confirmed question and free-amenities answer exactly.'
    assert sum(question_text in compact(item['text']) for item in questions) == 1, \
        'Do not duplicate the trial-amenities question.'
    training_questions = [question for question in questions if 'トレーニング' in compact(question['text'])]
    assert len(training_questions) == 1 and all(phrase in compact(training_questions[0]['text']) for phrase in
        ('コアストレッチだけ', 'ご希望の方に限り', '別のトレーニングプラン')), \
        'Explain the separate training service only for customers who request it in the FAQ.'


def check_store_identity(scan, page, store=None):
    body = next(element for element in scan.elements if element['tag'] == 'body')
    expected_slug = store['slug'] if store else 'all'
    assert body['attrs'].get('data-store') == expected_slug, \
        f'{page.relative_to(ROOT)} has the wrong store identity.'
    assert '準備中' not in compact(body['text']), \
        f'{page.relative_to(ROOT)} still describes its authorized reservation route as unavailable.'
    hero = next(element for element in scan.elements if element['attrs'].get('id') == 'top')
    hero_labels = [element for element in scan.elements
                   if has_class(element, 'hero-label') and is_within(element, hero)]
    if not store:
        assert not hero_labels and 'Dr.coreのコアストレッチ' not in compact(hero['text']), \
            'Remove the entire top-page hero label while retaining store labels.'
        assert 'access' not in scan.ids, 'The top page must not present one store as its sole access location.'
        return
    assert len(hero_labels) == 1 and hero_labels[0]['tag'] == 'p', \
        f'{store["slug"]} must retain its hero-label paragraph.'
    visual = next(element for element in scan.elements if has_class(element, 'hero-visual'))
    assert is_within(hero_labels[0], visual), \
        f'{store["slug"]} must retain its store label within the first-screen visual.'
    hero_names = [element for element in scan.elements if has_class(element, 'hero-store-name')]
    hero_stations = [element for element in scan.elements if has_class(element, 'hero-store-station')]
    assert len(hero_names) == 1 and is_within(hero_names[0], hero_labels[0]) \
        and store['name'] in compact(hero_names[0]['text']), \
        f'{store["slug"]} must identify the corresponding store in its hero.'
    assert len(hero_stations) == 1 and is_within(hero_stations[0], hero_labels[0]) \
        and store['station'] in compact(hero_stations[0]['text']) \
        and f'徒歩{store["minutes"]}分' in compact(hero_stations[0]['text']), \
        f'{store["slug"]} hero must retain its correct station and walking time.'
    title = next(element for element in scan.elements if element['tag'] == 'title')
    assert store['name'] in compact(title['text']) and 'Dr.core' in compact(title['text']) \
        and store['station'] in compact(title['text']) \
        and f'徒歩{store["minutes"]}分' in compact(title['text']), \
        f'{store["slug"]} page title must identify the Dr.core store.'
    for field in ('description', 'og:title', 'og:description'):
        metadata_text = compact([scan.metadata.get(field, '')])
        assert store['name'] in metadata_text and store['station'] in metadata_text \
            and f'徒歩{store["minutes"]}分' in metadata_text, \
            f'{store["slug"]} {field} must identify its corresponding store, station and walking time.'
    access = next(element for element in scan.elements if element['attrs'].get('id') == 'access')
    access_text = compact(access['text'])
    for field in ('name', 'address', 'building', 'station'):
        assert compact([store[field]]) in access_text, \
            f'{store["slug"]} access information has the wrong {field}.'
    assert f'徒歩{store["minutes"]}分' in access_text, \
        f'{store["slug"]} access information has the wrong walking time.'
    images = [element for element in scan.elements
              if element['tag'] == 'img' and is_within(element, access)]
    assert len(images) == 1 and local_path(images[0]['attrs'].get('src', ''), page) == ROOT / store['photo'], \
        f'{store["slug"]} access section must use its corresponding local store photo.'
    assert any(local_path(anchor['attrs'].get('href', ''), page) == PAGE for anchor in scan.anchors), \
        f'{store["slug"]} must link back to the Recovery top page.'


def check_store_navigation(scan, page):
    locations = next(element for element in scan.elements if element['attrs'].get('id') == 'locations')
    cards = [element for element in scan.elements if has_class(element, 'studio')
             and is_within(element, locations)]
    assert len(cards) == 2, 'Each Recovery LP must retain both store-selection cards.'
    for store, card in zip(load_stores(), cards):
        card_text = compact(card['text'])
        for field in ('name', 'address', 'building', 'station'):
            assert compact([store[field]]) in card_text, \
                f'Store-selection card {store["slug"]} has the wrong {field}.'
        assert f'徒歩{store["minutes"]}分' in card_text, \
            f'Store-selection card {store["slug"]} has the wrong walking time.'
        images = [element for element in scan.elements
                  if element['tag'] == 'img' and is_within(element, card)]
        assert len(images) == 1 and local_path(images[0]['attrs'].get('src', ''), page) == ROOT / store['photo'], \
            f'Store-selection card {store["slug"]} must use the corresponding local photo.'
        destination = ROOT / 'gyms' / store['slug'] / 'index.html'
        assert any(is_within(anchor, card) and local_path(anchor['attrs'].get('href', ''), page) == destination
                   for anchor in scan.anchors), \
            f'Store-selection card {store["slug"]} must link to its Recovery LP.'


def check_voice_photo(scan, container, voice, page):
    slots = [element for element in scan.elements if is_within(element, container)
             and (has_class(element, 'voice-photo-placeholder') or has_class(element, 'voice-photo'))]
    slug = voice['slug']
    assert len(slots) == 1, f'Voice {slug} needs exactly one replaceable photo frame.'
    images = [element for element in scan.elements
              if element['tag'] == 'img' and is_within(element, slots[0])]
    photo = voice.get('photo')
    if photo:
        assert has_class(slots[0], 'voice-photo') and len(images) == 1, \
            f'Voice {slug} must show its supplied photo in the photo frame.'
        assert local_path(images[0]['attrs'].get('src', ''), page) == (ROOT / photo).resolve(), \
            f'Voice {slug} must use the corresponding local photo asset.'
        assert images[0]['attrs'].get('alt', '').strip(), f'Voice {slug} photo needs an accessible description.'
        if voice.get('photo_alt'):
            assert images[0]['attrs']['alt'] == voice['photo_alt'], \
                f'Voice {slug} photo must preserve its supplied description.'
    else:
        assert has_class(slots[0], 'voice-photo-placeholder') and not images \
            and slots[0]['attrs'].get('role') == 'img' \
            and voice['name'] in slots[0]['attrs'].get('aria-label', ''), \
            f'Voice {slug} must retain a neutral, named placeholder until a photo is supplied.'
    return slots[0]


def check_voice_results_note(scan, container):
    notes = [element for element in scan.elements
             if has_class(element, 'voice-results-note') and is_within(element, container)]
    assert len(notes) == 1 and compact(notes[0]['text']) == VOICE_RESULTS_NOTE, \
        'Customer voices must carry the personal-impressions and individual-differences note.'


def check_voices(home, page=PAGE, verify_articles=True, report_prefix=''):
    source = ROOT.parent / 'data/voices.json'
    assert source.is_file(), 'Missing shared voice data.'
    voices = json.loads(source.read_text(encoding='utf-8'))
    assert isinstance(voices, list), 'Voice data must be an array.'
    assert tuple(voice['slug'] for voice in voices) == VOICE_IDS, 'Voice cards must remain ordered A, D, C.'
    assert all(voice.get('is_sample') is True for voice in voices), \
        'These authored manuscripts must remain samples until actual interviews are confirmed.'
    voice_section = next(element for element in home.elements if element['attrs'].get('id') == 'voices')
    check_voice_results_note(home, voice_section)
    cards = [element for element in home.elements if has_class(element, 'voice-card')]
    assert tuple(card['attrs'].get('data-voice-id') for card in cards) == VOICE_IDS, \
        'The homepage must contain the corresponding A / D / C cards.'
    tracks = [element for element in home.elements if element['attrs'].get('id') == 'voice-track']
    assert len(tracks) == 1 and tracks[0]['attrs'].get('tabindex') == '0' \
        and all(is_within(card, tracks[0]) for card in cards), \
        'All voice cards must be in one keyboard-accessible scroll region.'
    for class_name in ('voice-prev', 'voice-next'):
        buttons = [element for element in home.elements
                   if element['tag'] == 'button' and has_class(element, class_name)]
        assert len(buttons) == 1 and buttons[0]['attrs'].get('aria-controls') == 'voice-track' \
            and buttons[0]['attrs'].get('aria-label') and buttons[0]['attrs'].get('type') == 'button', \
            'Voice navigation must have named buttons controlling the scroll region.'

    for voice, card in zip(voices, cards):
        slug = voice['slug']
        profile = VOICE_PROFILES[slug]
        assert tuple(voice[field] for field in ('name', 'age', 'attribute', 'theme')) == profile, \
            f'Voice {slug} profile differs from supplied information.'
        card_text = compact(card['text'])
        editorial_labels = [element for element in home.elements
                            if has_class(element, 'voice-editorial-label') and is_within(element, card)]
        if slug == 'a':
            assert voice.get('photo') and voice.get('editorial_label') is None and not editorial_labels, \
                'The A card must show its supplied photo without the former pending interview/photo label.'
            assert voice.get('card_title') == '在宅ワークの昼休みに、\n自分の身体を整える時間。' \
                and voice.get('card_intro') == '在宅ワークで座りっぱなしになりがちな毎日。平日昼の30分を身体のメンテナンスに使うことで、午後に向けて気持ちを切り替える時間にもなっています。', \
                'The A sample must preserve its supplied weekday-daytime title and introduction.'
        else:
            assert not editorial_labels, 'Do not attach the A daytime-image label to other customer cards.'
        for phrase in profile[:2]:
            assert compact([phrase]) in card_text, f'Wrong identity/theme on voice card {slug}: {phrase}'
        identity = [element for element in home.elements
                    if is_within(element, card) and has_class(element, 'voice-identity')]
        assert len(identity) == 1 and compact(identity[0]['text']) == f'{profile[0]}｜{profile[1]}', \
            f'Voice card {slug} must show only the supplied name and age.'
        assert '掲載イメージ（サンプル）' not in card_text \
            and not any(is_within(element, card) and any(has_class(element, name) for name in
                        ('voice-theme', 'voice-concerns')) for element in home.elements), \
            f'Voice card {slug} must omit the removed presentation elements.'
        for field, class_name in (('card_title', 'voice-card-title'), ('card_intro', 'voice-card-intro')):
            if voice.get(field):
                elements = [element for element in home.elements
                            if is_within(element, card) and has_class(element, class_name)]
                assert len(elements) == 1 and compact(elements[0]['text']) == compact([voice[field]]), \
                    f'Card {slug} does not preserve the supplied {field}.'
                if field == 'card_title':
                    lines = [element for element in home.elements
                             if element['tag'] == 'span' and element['parent'] is elements[0]]
                    assert len(lines) == 2 and [compact(line['text']) for line in lines] == \
                        [compact([line]) for line in voice[field].splitlines()], \
                        f'Card {slug} must preserve both complete title lines.'
        links = [anchor for anchor in home.anchors if is_within(anchor, card)
                 and has_class(anchor, 'voice-read-more')]
        assert len(links) == 1, f'Expected one article link on voice card {slug}.'
        photo_slot = check_voice_photo(home, card, voice, page)
        assert has_class(links[0], 'voice-card-link') and is_within(photo_slot, links[0]) \
            and is_within(identity[0], links[0]) \
            and all(is_within(element, links[0]) for element in home.elements
                    if is_within(element, card) and any(has_class(element, name) for name in
                        ('voice-card-title', 'voice-card-intro'))), \
            f'Voice card {slug} must link its photo and all presentation content to the article.'
        article_path = ROOT / 'voices' / slug / 'index.html'
        assert local_path(links[0]['attrs']['href'], page) == article_path, \
            f'Voice {slug} URL does not resolve to its article.'
        if not verify_articles:
            continue
        article = check_page(article_path)
        bodies = [element for element in article.elements if element['tag'] == 'body']
        assert len(bodies) == 1 and bodies[0]['attrs'].get('data-voice-id') == slug, \
            f'Wrong voice identity on article {slug}.'
        article_text = compact(bodies[0]['text'])
        article_cards = [element for element in article.elements
                         if element['tag'] == 'article' and has_class(element, 'voice-article')]
        assert len(article_cards) == 1, f'Expected one main voice article: {slug}.'
        check_voice_photo(article, article_cards[0], voice, article_path)
        check_voice_results_note(article, article_cards[0])
        for phrase in profile:
            assert compact([phrase]) in article_text, f'Wrong identity/theme on article {slug}: {phrase}'
        heading = next(element for element in article.elements if element['tag'] == 'h1')
        if voice.get('article_title'):
            assert compact(heading['text']) == compact([voice['article_title']]), \
                f'Article {slug} does not preserve the supplied title.'
        else:
            assert voice['name'] in compact(heading['text']), f'Wrong article title identity: {slug}.'
        notices = [element for element in article.elements
                   if has_class(element, 'voice-sample-notice') or has_class(element, 'voice-sample-label')]
        presentation_text = compact(article.display_text) + compact(article.metadata.values())
        assert not notices and all(compact([phrase]) not in presentation_text for phrase in (
            '掲載イメージ（サンプル）',
            'この文章は確認用のサンプルです。実際のお客様への取材内容ではありません。',
        )), f'Article {slug} must omit the removed public sample notice and wording.'
        if voice.get('is_sample', True):
            assert 'noindex' in {token.strip().lower() for token in article.metadata.get('robots', '').split(',')}, \
                f'Sample article {slug} must remain noindex.'
        pending = [element for element in article.elements if has_class(element, 'voice-manuscript-pending')]
        supplied_paragraphs = voice.get('paragraphs')
        if supplied_paragraphs:
            assert not pending, f'Article {slug} still shows a pending block despite supplied manuscript.'
            article_bodies = [element for element in article.elements if has_class(element, 'voice-article-body')]
            assert len(article_bodies) == 1, f'Expected one manuscript body on article {slug}.'
            paragraphs = [element for element in article.elements
                          if element['tag'] == 'p' and is_within(element, article_bodies[0])]
            assert [compact(element['text']) for element in paragraphs] == \
                [compact([paragraph]) for paragraph in supplied_paragraphs], \
                f'Article {slug} changed, omitted, truncated, or reordered supplied paragraphs.'
        else:
            assert len(pending) == 1 and '原稿' in compact(pending[0]['text']) \
                and '未提供' in compact(pending[0]['text']), f'Missing manuscript-pending disclosure: {slug}.'
        assert '../../#voices' in article.links, f'Missing return link on article {slug}.'
        ctas = [anchor for anchor in article.anchors if anchor['attrs'].get('data-position') == 'voice-article']
        assert len(ctas) == 1 and ctas[0]['attrs'].get('href') == RESERVATION_URLS['voice'] \
            and compact(ctas[0]['text']) == '初回体験予約' \
            and ctas[0]['attrs'].get('target') == '_blank' \
            and 'noopener' in ctas[0]['attrs'].get('rel', '').split() \
            and 'data-reservation' in ctas[0]['attrs'] and '../../#trial' not in article.links, \
            f'Wrong reservation CTA on article {slug}.'
        print(f'{report_prefix}voices/{slug}/index.html: OK — corresponding identity, manuscript state, assets and links.')


def check_publication(pages, expected_origin=''):
    canonical_urls = {}
    for page, scan in pages.items():
        canonicals = [element['attrs'].get('href', '') for element in scan.elements
                      if element['tag'] == 'link'
                      and 'canonical' in element['attrs'].get('rel', '').split()]
        assert len(canonicals) <= 1, f'{page.relative_to(ROOT)} has duplicate canonicals.'
        canonical_urls[page] = canonicals[0] if canonicals else ''
    origin = expected_origin.rstrip('/')
    if not origin and canonical_urls[PAGE]:
        parsed = urlparse(canonical_urls[PAGE])
        assert parsed.scheme in {'https', 'http'} and parsed.netloc \
            and parsed.path == '/' and not parsed.query and not parsed.fragment, \
            'The top canonical must identify the Recovery publication origin.'
        origin = canonical_urls[PAGE].rstrip('/')
    expected_urls = []
    for page, scan in pages.items():
        relative = page.relative_to(ROOT).parent.as_posix()
        path = '/' if relative == '.' else f'/{relative}/'
        expected_url = origin + path if origin else ''
        assert canonical_urls[page] == expected_url, \
            f'{page.relative_to(ROOT)} has the wrong canonical; expected {expected_url or "none"}.'
        if origin:
            expected_urls.append(expected_url)
            assert scan.metadata.get('og:url') == expected_url, \
                f'{page.relative_to(ROOT)} has the wrong Open Graph URL.'
            image = scan.metadata.get('og:image', '')
            hero_photos = [element for element in scan.elements if has_class(element, 'hero-photo')]
            hero_images = [element for element in scan.elements if element['tag'] == 'img'
                           and len(hero_photos) == 1 and is_within(element, hero_photos[0])]
            assert len(hero_images) == 1, 'Each published LP must retain its approved hero photo.'
            hero_path = local_path(hero_images[0]['attrs'].get('src', ''), page)
            assert hero_path is not None and hero_path.is_file(), 'The hero photo must be a local Recovery asset.'
            assert image == origin + '/' + hero_path.relative_to(ROOT).as_posix(), \
                f'{page.relative_to(ROOT)} Open Graph image must match its approved hero photo.'
        assert 'noindex' not in scan.metadata.get('robots', '').lower(), \
            f'The public Recovery LP must remain indexable: {page.relative_to(ROOT)}'
    sitemap = ROOT / 'sitemap.xml'
    assert sitemap.is_file(), 'Missing Recovery sitemap.'
    sitemap_tree = ET.parse(sitemap)
    assert sitemap_tree.getroot().tag == '{http://www.sitemaps.org/schemas/sitemap/0.9}urlset', \
        'The sitemap must use the standard sitemap namespace.'
    sitemap_urls = [element.text or '' for element in
                    sitemap_tree.findall('{http://www.sitemaps.org/schemas/sitemap/0.9}url/'
                                         '{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    assert Counter(sitemap_urls) == Counter(expected_urls), \
        'The sitemap must contain exactly the top and two store LPs when an origin is supplied.'
    assert not any('/voices/' in url for url in sitemap_urls), 'Sample articles must stay out of the sitemap.'
    robots = (ROOT / 'robots.txt').read_text(encoding='utf-8')
    assert re.search(r'^User-agent:\s*\*\s*$', robots, re.M) \
        and re.search(r'^Allow:\s*/\s*$', robots, re.M), 'Allow crawling of the Recovery LPs.'
    disallows = re.findall(r'^Disallow:\s*(\S*)\s*$', robots, re.M)
    assert not any(rule in {'/', '/gyms', '/gyms/', '/gyms/*'} for rule in disallows), \
        'Do not block the public Recovery store pages in robots.txt.'
    sitemap_lines = re.findall(r'^Sitemap:\s*(\S+)\s*$', robots, re.M)
    assert sitemap_lines == ([origin + '/sitemap.xml'] if origin else []), \
        'robots.txt must point to the corresponding publication sitemap.'


def check_pending_content(allow_pending_content=False):
    data = json.loads((ROOT.parent / 'data/recovery-plans.json').read_text(encoding='utf-8'))
    prices = checked_payg_prices(data)
    pending_prices = [field for field, _ in PAYG_OPTIONS
                      if prices[field] is None and prices.get('unconfirmed_price_display') != 'contact_store']
    pending_markers = []
    for page in sorted(ROOT.rglob('*.html')):
        scan = Scan()
        scan.feed(page.read_text(encoding='utf-8'))
        pending_markers.extend(page for element in scan.elements
                               if 'data-pending-content' in element['attrs'])
    description = (f'{len(pending_markers)} data-pending-content elements; '
                   f'null pay_as_you_go prices: {", ".join(pending_prices) or "none"}')
    assert allow_pending_content or not (pending_markers or pending_prices), (
        f'Publication blocked by pending content ({description}). '
        'Use --allow-pending-content only for local DRAFT verification.'
    )
    if allow_pending_content:
        print(f'DRAFT — pending content allowed for local checks only: {description}.')
    return len(pending_markers), len(pending_prices)


def main(expected_origin='', allow_pending_content=False):
    pending_markers, pending_prices = check_pending_content(allow_pending_content)
    report_prefix = 'DRAFT — ' if allow_pending_content else ''
    stores = load_stores()
    pages = {PAGE: check_page(PAGE)}
    check_home(pages[PAGE], PAGE)
    check_voices(pages[PAGE], PAGE, report_prefix=report_prefix)
    for store in stores:
        page = ROOT / 'gyms' / store['slug'] / 'index.html'
        scan = check_page(page)
        pages[page] = scan
        check_home(scan, page, store)
        check_voices(scan, page, verify_articles=False)
    check_publication(pages, expected_origin)
    for page, scan in pages.items():
        print(f'{report_prefix}{page.relative_to(ROOT)}: OK — {len(scan.links)} links, {len(scan.assets)} assets, '
              f'{len(scan.ids)} unique IDs; corresponding Recovery copy, reservation route and prices passed.')
    if allow_pending_content:
        print(f'DRAFT checks passed with {pending_markers} pending content elements and {pending_prices} pending prices; '
              'local verification only, not publication approval.')
    else:
        print('Verified three Recovery LPs, the shared sample articles, reservation destinations and publication metadata.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin', default='', help='Optional expected publication origin for canonical and sitemap checks.')
    parser.add_argument('--allow-pending-content', action='store_true',
                        help='Allow unconfirmed content only for local DRAFT checks; never use for publication.')
    args = parser.parse_args()
    main(args.origin, args.allow_pending_content)
