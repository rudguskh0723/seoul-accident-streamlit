"""서울시 교통사고와 PM 안전 격차 대시보드. 실행: streamlit run app.py"""
import json
from pathlib import Path
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SPECIAL = ['대형사고', '고속국도사고', '음주사고', '무면허사고', '뺑소니사고']

st.set_page_config(page_title='서울 PM 사고 대시보드', page_icon='🛴', layout='wide')


YEARS = [2019, 2020]
COLORS = ['#63789B', '#007766']
LIGHT = ['#ABB8CD', '#8ABEB4']
SECTIONS = ['시간대', '사고 유형', '충돌 상대', '특수사고']
HOURLY_SHARE = 'PM 사고의 시간대 분포'
TRAFFIC_SHARE = '같은 시간 전체 사고 중 PM 비율'
STYLE = """
<style>
.block-container {max-width:1040px; padding-top:4.2rem; padding-bottom:2rem;}
.stApp {background:#f5f7f8; color:#172d38;}
[data-testid="stHeader"] {background:transparent; height:3rem;}
h1,h2,h3,p,label,button {font-family:Inter,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;}
h1,h2,h3 {letter-spacing:-.045em;}
.mast {border-left:5px solid #008773;padding-left:1.1rem;margin:0 0 .35rem;}
.mast h1 {font-size:clamp(1.8rem,4vw,2.45rem);font-weight:750;color:#172d38;line-height:1.2;padding:0;margin:0;}
.mast p {font-size:.96rem;color:#4d6570;margin:.45rem 0 0;}
.st-key-panel {background:white;border:1px solid #d8e2e2;border-radius:18px;padding:clamp(.85rem,2.8vw,1.65rem);}
.st-key-panel h2 {font-size:clamp(1.23rem,3vw,1.55rem);margin:0;padding:0;}
[data-testid="stButtonGroup"] {gap:.25rem;}
.st-key-nav button {font-size:.96rem;font-weight:650;border-radius:.55rem;min-height:2.6rem;}
button[data-testid="stBaseButton-segmented_controlActive"] {color:white!important;background:#006c5d!important;border-color:#006c5d!important;}
.compare {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid #d9e2e4;border-radius:13px;overflow:hidden;margin:.15rem 0 .2rem;}
.stat {padding:.8rem 1.05rem;background:#f6f8fa;color:#263c48;min-width:0;}
.stat + .stat {border-left:1px solid #d9e2e4;}
.stat:nth-child(2) {background:#edf6f3;}
.stat small,.stat b,.stat span {display:block;}
.stat small {font-size:.86rem;font-weight:640;color:#385561;}
.stat b {font:700 clamp(1.28rem,3.7vw,1.9rem)/1.3 Inter,-apple-system,sans-serif;letter-spacing:-.04em;margin:.25rem 0;color:#203747;}
.stat:nth-child(2) b {color:#006d5d;}
.stat span {font-size:.85rem;color:#465d67;}
.takeaway {background:#eef6f3; color:#274e45; border-radius:9px; padding:.7rem 1rem; line-height:1.55; font-size:.95rem;}

@media(max-width:600px){.block-container{padding:3.65rem .75rem 1.25rem;}.stat{padding:.65rem .45rem;}.stat small,.stat span{font-size:.76rem;}.st-key-nav button{min-height:2.5rem;}}
@media(prefers-color-scheme:dark){.stApp{background:var(--background-color,#f5f7f8);color:var(--text-color,#172d38);}.st-key-panel{background:var(--secondary-background-color,white);}.mast h1,.mast p,.section-kicker{color:var(--text-color,#172d38);}}
</style>
"""


@st.cache_data
def read_stats():
    """각 화면에 필요한 연도별 집계만 불러온다."""
    data = json.loads(Path(__file__).with_name('stats.json').read_text(encoding='utf-8'))
    data['traffic'] = pd.DataFrame(data['traffic'], columns=YEARS)
    data['all_special'] = pd.DataFrame(data['all_special'], index=YEARS, columns=SPECIAL)
    return data


def compare_counts(frame, group, categories):
    return (frame.groupby([group, '연도'])['건수'].sum().unstack('연도', fill_value=0)
            .reindex(index=categories, columns=YEARS, fill_value=0).astype(int))


def number(value, unit, signed=False):
    if pd.isna(value):
        return '—'
    if unit == '건':
        return (f'{int(value):+,}' if signed and value else f'{int(value):,}') + unit
    return (f'{value:+,.2f}' if signed and value else f'{value:,.2f}') + unit


def scorecard(values, unit, notes):
    difference = values[2020] - values[2019]
    diff_unit = '%p' if unit == '%' else unit
    cells = [(f'{year}년', number(values[year], unit), notes[year]) for year in YEARS]
    cells.append(('두 해의 차이', number(difference, diff_unit, signed=True), '2020년 − 2019년'))
    html = ''.join(f'<div class="stat"><small>{escape(label)}</small><b>{escape(value)}</b>'
                   f'<span>{escape(note)}</span></div>' for label, value, note in cells)
    st.markdown(f'<div class="compare">{html}</div>', unsafe_allow_html=True)


def insight(text):
    st.markdown(f'<div class="takeaway">{escape(text)}</div>', unsafe_allow_html=True)


def plot(frame, *, unit='건', line=False, horizontal=False, focus=None, suffix='', counts=None):
    fig = go.Figure()
    labels = list(frame.index)
    for i, year in enumerate(YEARS):
        values = frame[year]
        name = f'{year}년'
        category, value = ('y', 'x') if horizontal else ('x', 'y')
        numeric = '%{' + value + (':.2f}' if unit == '%' else ':,d}') + unit
        hover = '%{' + category + '}' + suffix + ' · ' + name + '<br>' + numeric
        custom = None
        if counts is not None:
            custom = counts[year].to_numpy()
            hover += ' (PM 사고 %{customdata:,d}건)'
        style = dict(name=name, customdata=custom, hovertemplate=hover+'<extra></extra>')
        if line:
            fig.add_trace(go.Scatter(x=labels, y=values, mode='lines+markers',
                                     line=dict(color=COLORS[i], width=2.8, dash='dot' if i==0 else 'solid'),
                                     marker=dict(size=6, symbol='circle-open' if i==0 else 'circle'), **style))
        else:
            colors = [COLORS[i] if focus is None or v == focus else LIGHT[i] for v in labels]
            fig.add_trace(go.Bar(orientation='h' if horizontal else 'v',
                                 **{category:labels, value:values}, marker_color=colors, **style))
    if line and focus is not None:
        fig.add_vline(x=focus, line_color='#7c9295', line_width=1, line_dash='dot')
    if horizontal:
        fig.update_yaxes(autorange='reversed', type='category', automargin=True,
                         categoryorder='array', categoryarray=labels)
        fig.update_xaxes(title_text=unit, gridcolor='#e3e9eb', rangemode='tozero')
    else:
        step = 3 if len(labels) == 24 else 1
        fig.update_xaxes(tickmode='array', tickvals=labels[::step], ticktext=[f'{x}{suffix}' for x in labels[::step]],
                         showgrid=False)
        fig.update_yaxes(title_text=unit, gridcolor='#e3e9eb', rangemode='tozero')
    fig.update_layout(height=max(260, len(labels)*36 + 65) if horizontal else 255,
                      template='plotly_white', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(family='Inter, Apple SD Gothic Neo, Malgun Gothic, sans-serif', size=13),
                      barmode='group', bargap=.24, bargroupgap=.08,
                      legend=dict(orientation='h', x=0, y=1.02, yanchor='bottom'),
                      margin=dict(l=4,r=12,t=28,b=5))
    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False}, theme='streamlit')


def display_table(table):
    with st.expander('수치를 표로 보기'):
        st.dataframe(table.rename(columns=str).round(2), width='stretch')


def hourly(pm, traffic, totals):
    st.header('어느 시간에 PM 사고가 많았을까요?')
    col1, col2 = st.columns([2, 1])
    mode = col1.selectbox('비교할 비율', [HOURLY_SHARE, TRAFFIC_SHARE], key='hour_metric')
    hour = col2.selectbox('살펴볼 시간', range(24), index=18, format_func=lambda x:f'{x:02d}:00–{x:02d}:59', key='hour')
    counts = compare_counts(pm, '시간', range(24))
    if mode == HOURLY_SHARE:
        ratios = counts.div(totals.replace(0, np.nan), axis='columns') * 100
        denominators = totals
        basis = '선택한 시간의 PM 사고 ÷ 그해 전체 PM 사고 × 100'
    else:
        ratios = counts.div(traffic.replace(0, np.nan)) * 100
        denominators = traffic.loc[hour]
        basis = '선택한 시간의 PM 사고 ÷ 그해 같은 시간의 서울 전체 교통사고 × 100'
    st.caption(f'{basis} · 이용 횟수·주행거리 자료는 없어 1회 탑승당 위험률은 계산할 수 없습니다.')
    notes = {y:f'{counts.at[hour,y]:,}건 / {denominators[y]:,}건' for y in YEARS}
    scorecard(ratios.loc[hour], '%', notes)
    plot(ratios, unit='%', line=True, suffix='시', focus=hour, counts=counts)
    obs = pm.loc[pm['시간'].eq(hour)]
    count = int(obs['건수'].sum())
    if count:
        serious = int(obs['사망중상자수'].sum())
        insight(f'{hour:02d}시대 두 해 합계는 {count:,}건입니다. 이 사고들에서 {serious:,}명이 사망하거나 중상을 입었습니다(사고당 {serious/count:.2f}명).')
    display_table(counts.add_suffix('년 PM 사고(건)').join(ratios.add_suffix('년 비율(%)')).rename_axis('시간'))


TYPE_LABELS = {
    '차대차': 'PM과 다른 차량',
    '차대사람': 'PM과 보행자',
    '차량단독': 'PM 단독 사고',
}


def accident_types(pm):
    st.header('PM은 어떤 사고에 관련됐을까요?')
    st.caption('원자료는 PM을 차량 쪽에 포함합니다. 다른 차량에는 승용차, 이륜차, 자전거, 다른 PM 등이 포함됩니다.')
    groups = pm.groupby('유형')['건수'].sum().sort_values(ascending=False).index.tolist()
    choice = st.selectbox('사고 유형', ['전체 유형', *groups], key='accident_type',
                          format_func=lambda value: TYPE_LABELS.get(value, value))
    all_types = choice == '전체 유형'
    filtered = pm if all_types else pm[pm['유형'].eq(choice)]
    group = '유형' if all_types else '세부 유형'
    table = compare_counts(filtered, group, filtered.groupby(group)['건수'].sum().sort_values(ascending=False).index)
    if all_types:
        table = table.rename(index=TYPE_LABELS)
    else:
        st.caption(f'원자료 분류명은 ‘{choice}’입니다.')
    label = TYPE_LABELS.get(choice, choice)
    scorecard(table.sum(), '건', {y:label for y in YEARS})
    plot(table, horizontal=True)
    if len(table):
        leading = table.sum(axis=1).idxmax()
        insight(f'두 해를 합쳐 가장 많이 기록된 유형은 ‘{leading}’입니다({table.loc[leading].sum():,}건).')
    display_table(table.rename_axis(group))


def partners(pm):
    st.header('PM은 누구와 부딪혔을까요?')
    role_col, partner_col = st.columns([1.2, 1])
    role = role_col.radio('사고 기록상 PM의 역할', ['전체', 'PM이 가해 측', 'PM이 피해 측'],
                          horizontal=True, key='partner_role')
    filtered = pm if role == '전체' else pm.loc[pm[role]]
    ordered = pm.groupby('상대')['건수'].sum().sort_values(ascending=False).index.tolist()
    choice = partner_col.selectbox('충돌 상대', ['모든 상대', *ordered], key='partner')
    table = compare_counts(filtered, '상대', ordered)
    if choice == '모든 상대':
        rows, counts, focus = filtered, table.sum(), None
    else:
        rows, counts, focus = filtered.loc[filtered['상대'].eq(choice)], table.loc[choice], choice
    damage = rows.groupby('연도')['총인명피해자수'].sum().reindex(YEARS, fill_value=0)
    scorecard(counts, '건', {y:f'사고 관련 인명피해 {int(damage[y]):,}명' for y in YEARS})
    st.markdown(f'**{role} · 상대별 사고 건수**')
    plot(table, horizontal=True, focus=focus)
    if rows.empty:
        st.caption('선택한 역할과 상대에 해당하는 사고가 두 해 모두 0건입니다.')
    elif choice in ['승용차','이륜차','화물차','승합차']:
        insight('차량과 만나는 교차로와 주차장 출입구에서는 진입 전 속도를 줄이고, 회전하거나 나오는 차량을 확인하세요.')
    elif choice == '보행자':
        insight('보행자가 몰리는 곳에서는 내려서 끌고 이동하세요. 사람 사이로 지나가면 서로의 움직임을 예측하기 어렵습니다.')
    st.caption('PM끼리의 사고는 가해 측과 피해 측에 각각 포함하고, 전체에서는 한 건으로 셉니다. '
               '단독 사고는 별도 항목으로 표시합니다. 인명피해는 사고 관련자 전체의 합계입니다.')
    display_table(table.rename_axis('충돌 상대'))


def special(special_stats, all_special):
    st.header('특수사고 중 PM 관련 사고는 몇 건일까요?')
    selected = st.selectbox('특수사고 종류', ['무면허사고','음주사고','뺑소니사고','대형사고','고속국도사고'], key='special_type')
    rows = pd.DataFrame(special_stats[selected], columns=['연도', '월', '건수'])
    months = compare_counts(rows, '월', range(1, 13))
    totals = months.sum()
    scorecard(totals, '건', {y:f'전체 {selected} {int(all_special.at[y,selected]):,}건 중' for y in YEARS})
    if totals.sum():
        st.markdown(f'**{selected} · 월별 PM 사고 건수**')
        plot(months, suffix='월')
    else:
        insight(f'두 해 모두 {selected}에 해당하는 PM 사고 기록이 0건입니다.')
    st.caption('사고번호가 해당 특수사고 시트에 있는 PM 관련 사고를 셉니다. 한 사고에 여러 유형이 적용될 수 있으며, 누가 위반했는지는 이 분류만으로 알 수 없습니다.')
    display_table(months.rename_axis('월'))


def keep_section_selected():
    if st.session_state.nav is None:
        st.session_state.nav = st.session_state.get('active_section', SECTIONS[0])
    st.session_state.active_section = st.session_state.nav


def main():
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown('<div class="mast"><h1>서울 PM 사고 대시보드</h1>'
                '<p>개인형 이동수단이 관련된 서울 교통사고 · 2019년과 2020년 비교</p></div>', unsafe_allow_html=True)
    try:
        data = read_stats()
    except (OSError, ValueError):
        st.error('배포 폴더의 stats.json을 확인해 주세요.')
        st.stop()
    hours = pd.DataFrame(data['hourly'])
    totals = hours.groupby('연도')['건수'].sum().reindex(YEARS, fill_value=0)
    pct = (totals[2020] / totals[2019] - 1) * 100 if totals[2019] else np.nan
    change = f' ({pct:+.1f}%)' if pd.notna(pct) else ''
    st.caption(f'연간 PM 사고　2019년 {totals[2019]:,}건　→　2020년 {totals[2020]:,}건{change}')
    section = st.segmented_control('살펴볼 항목', SECTIONS, default='시간대', key='nav',
                                   label_visibility='collapsed', width='stretch', on_change=keep_section_selected)
    with st.container(key='panel'):
        if section in (None, '시간대'):
            hourly(hours, data['traffic'], totals)
        elif section == '사고 유형':
            accident_types(pd.DataFrame(data['types']))
        elif section == '충돌 상대':
            partners(pd.DataFrame(data['partners']))
        else:
            special(data['special'], data['all_special'])
    st.caption('서울시 교통사고 기록 · PM이 가해 측 또는 피해 측인 사고를 사고번호당 한 번 집계했습니다.')


if __name__ == '__main__':
    main()
