import {
  Callout,
  Card,
  CardBody,
  CardHeader,
  Divider,
  Grid,
  H1,
  H2,
  H3,
  Pill,
  Row,
  Stack,
  Table,
  Text,
  useHostTheme,
} from "cursor/canvas";

/* 全页同一套视觉语言：绿 = 好或过关，橙 = 差或不过关，框 = 决定结果的格子，标签 = 状态。 */

type Tone = "good" | "bad" | "plain";

function useTone(tone: Tone) {
  const t = useHostTheme();
  return tone === "good" ? t.category.green : tone === "bad" ? t.category.orange : t.text.primary;
}

function Num({ v, tone = "plain", box = false }: { v: string; tone?: Tone; box?: boolean }) {
  const t = useHostTheme();
  const color = useTone(tone);
  return (
    <span
      style={{
        color,
        fontWeight: tone === "plain" && !box ? 400 : 600,
        border: box ? `1px solid ${t.stroke.primary}` : "none",
        borderRadius: 4,
        padding: box ? "1px 6px" : 0,
        whiteSpace: "nowrap",
      }}
    >
      {v}
    </span>
  );
}

function Verdict({ v, tone = "plain" }: { v: string; tone?: Tone }) {
  const t = useHostTheme();
  const color = useTone(tone);
  return (
    <span
      style={{
        color,
        border: `1px solid ${tone === "plain" ? t.stroke.secondary : color}`,
        borderRadius: 10,
        padding: "0 8px",
        fontSize: 12,
        lineHeight: "18px",
        fontWeight: 600,
        whiteSpace: "nowrap",
        display: "inline-block",
      }}
    >
      {v}
    </span>
  );
}

function Memo({ children }: { children: string }) {
  const t = useHostTheme();
  return (
    <div style={{ background: t.fill.tertiary, borderRadius: 6, padding: "10px 14px" }}>
      <Text weight="semibold">{children}</Text>
    </div>
  );
}

function Relay({ children }: { children: string }) {
  return (
    <Text size="small" tone="tertiary">
      → {children}
    </Text>
  );
}

function Points({ items }: { items: Array<[string, string]> }) {
  return (
    <Stack gap={6}>
      {items.map(([k, v]) => (
        <Text key={k} tone="secondary">
          <Text weight="semibold" tone="primary">
            {k}
          </Text>
          ：{v}
        </Text>
      ))}
    </Stack>
  );
}

function KeyFigure({ value, label, note, tone = "plain" }: { value: string; label: string; note: string; tone?: Tone }) {
  const t = useHostTheme();
  const color = useTone(tone);
  return (
    <div style={{ border: `1px solid ${t.stroke.tertiary}`, borderRadius: 6, padding: "10px 12px" }}>
      <Text weight="semibold" style={{ fontSize: 20, lineHeight: "26px", color }}>
        {value}
      </Text>
      <Text size="small" weight="semibold">
        {label}
      </Text>
      <Text size="small" tone="secondary">
        {note}
      </Text>
    </div>
  );
}

/* 菜单：每种做法两根条，上面是每年多赚的，下面是要担的偏离。同一把尺子。 */
function MenuBars({ rows, max }: { rows: Array<{ label: string; gain: number; risk: number; worst: string; focus?: boolean }>; max: number }) {
  const t = useHostTheme();
  return (
    <Stack gap={10}>
      {rows.map((r) => (
        <div key={r.label} style={{ display: "grid", gridTemplateColumns: "210px 1fr 190px", gap: 10, alignItems: "center" }}>
          <Text size="small" weight={r.focus ? "semibold" : "normal"}>
            {r.label}
          </Text>
          <Stack gap={3}>
            <div style={{ background: t.fill.tertiary, borderRadius: 3, height: 10 }}>
              <div style={{ width: `${(r.gain / max) * 100}%`, height: 10, borderRadius: 3, background: t.category.green }} />
            </div>
            <div style={{ background: t.fill.tertiary, borderRadius: 3, height: 10 }}>
              <div style={{ width: `${(r.risk / max) * 100}%`, height: 10, borderRadius: 3, background: t.category.orange }} />
            </div>
          </Stack>
          <Text size="small" tone="secondary">
            多 <Text weight="semibold" tone="primary">{r.gain}</Text> 点 · 偏离 <Text weight="semibold" tone="primary">{r.risk}</Text> 点 · 最差一年 {r.worst}
          </Text>
        </div>
      ))}
    </Stack>
  );
}

/* 逐年：零线以上是多赚的（绿），以下是少赚的（橙）。纵轴单位是组合的点。 */
function YearBars({ data }: { data: Array<[number, number]> }) {
  const t = useHostTheme();
  const unit = 15;
  const top = 7;
  const bottom = 2;
  const up = top * unit + 18;
  const down = bottom * unit + 4;
  const tick = (label: string, y: number) => (
    <span style={{ position: "absolute", right: 0, top: y - 9, fontSize: 11, lineHeight: "18px", color: t.text.tertiary, whiteSpace: "nowrap" }}>
      {label}
    </span>
  );
  return (
    <div style={{ display: "grid", gridTemplateColumns: "40px 1fr", columnGap: 8 }}>
      <div style={{ position: "relative", height: up + down }}>
        {tick("+7 点", up - top * unit)}
        {tick("0", up)}
        {tick("−2 点", up + bottom * unit)}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${data.length}, 1fr)`, columnGap: 4 }}>
        {data.map(([year, v]) => (
          <div key={year}>
            <div style={{ height: up, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center" }}>
              {v >= 1 ? (
                <span style={{ fontSize: 11, lineHeight: "16px", fontWeight: 600, color: t.text.primary }}>+{v.toFixed(1)}</span>
              ) : null}
              {v > 0 ? <div style={{ width: "72%", height: Math.max(v * unit, 1), background: t.category.green, borderRadius: "2px 2px 0 0" }} /> : null}
            </div>
            <div style={{ height: 1, background: t.stroke.primary }} />
            <div style={{ height: down, display: "flex", flexDirection: "column", alignItems: "center" }}>
              {v < 0 ? <div style={{ width: "72%", height: Math.max(-v * unit, 1), background: t.category.orange, borderRadius: "0 0 2px 2px" }} /> : null}
            </div>
            <div style={{ textAlign: "center", fontSize: 11, lineHeight: "16px", color: t.text.tertiary }}>{String(year).slice(2)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

const SLEEVE_YEARS: Array<[number, number]> = [
  [2006, 4.4],
  [2007, 6.9],
  [2008, -0.2],
  [2009, -0.1],
  [2010, -1.9],
  [2011, -0.7],
  [2012, 0],
  [2013, -0.9],
  [2014, 0.3],
  [2015, 4.7],
  [2016, -0.2],
  [2017, -0.2],
  [2018, -0.6],
  [2019, -0.9],
  [2020, 0.1],
  [2021, 1.7],
  [2022, -0.4],
  [2023, -1.1],
  [2024, -0.1],
  [2025, 0.2],
  [2026, 0.5],
];

export default function V7Prototype() {
  const t = useHostTheme();
  return (
    <Stack gap={30} style={{ maxWidth: 1080 }}>
      {/* ---------- 页首：结论在前 ---------- */}
      <Stack gap={10}>
        <H1>V7 原型：有用的因子只有强弱一族；A 股留一成当保险；只做场内基金，撑不起有把握的“大幅跑赢全拿美股”</H1>
        <Row gap={8} align="center" wrap>
          <Pill size="sm" active>
            第 5 版，已交上去
          </Pill>
          <Text size="small" tone="tertiary">
            2026-12-14 · 每一批都先登记再跑 · 代码和记录在 [#407](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/pull/407)，数据在 [#406](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/pull/406)
          </Text>
        </Row>
        <Text size="small" tone="secondary">
          愿景：选出强势 ETF 轮动持有，<span style={{ textDecoration: "underline" }}>稳定跑赢被动基准</span>。对照物：全拿美股（513500、513100 各半）。
        </Text>
      </Stack>

      <Grid columns="3fr 2fr" gap={16} align="stretch">
        <Card>
          <CardHeader trailing={<Verdict v="大幅跑赢：证据不够" tone="bad" />}>结论</CardHeader>
          <CardBody>
            <Stack gap={14}>
              <Text weight="semibold" style={{ fontSize: 20, lineHeight: "28px" }}>
                85 年里，分散地拿最强的行业每年多赚 4.6 到 4.8 点。最近十年是 0 上下。换算到我们买得到的池子，期望是每年多约 1.5 点。
              </Text>
              <Grid columns={4} gap={10} align="stretch">
                <KeyFigure value="30 多个" label="试过的信号" note="站得住的：强弱一族，加季节性" />
                <KeyFigure value="+4.8 点" label="1931–2015，分散版" note="偏离 5.7 点，最差一年 −8.2 点" tone="good" />
                <KeyFigure value="−2.1 到 +0.5 点" label="2016–2026，分散版" note="同样的做法，对全市场" tone="bad" />
                <KeyFigure value="约 1.5 点" label="我们的池子，期望" note="可能连续十年不赢" />
              </Grid>
              <Divider />
              <Points
                items={[
                  ["第二个因子", "行业的盈利动量在 A 股和美股都不过关；估值、股息、换手也不过关。"],
                  ["集中不是出路", "只拿最强的 1 个，85 年里每年多 7.2 点，但偏离 25 点，最差的一年少 50 点。"],
                  ["A 股这块钱", "留 10%，规则不动。平常每年少约 0.25 点，大行情那一年多 4 到 7 点。它是保险，不是收益来源。"],
                ]}
              />
            </Stack>
          </CardBody>
        </Card>
        <Stack gap={12}>
          <Callout tone="info" title="还留着的一件事：目标和约束，放掉哪一个">
            <Stack gap={6}>
              <Text>
                ① <Text weight="semibold">接受小幅</Text>：只做场内基金，目标改成每年多 1 到 2 点、少挨大亏。
              </Text>
              <Text>
                ② <Text weight="semibold">接受集中</Text>：只拿最强的 1 到 3 只，期望多 2 到 2.5 点，认下单年少 30 到 50 点。
              </Text>
              <Text>
                ③ <Text weight="semibold">放开约束</Text>：个股（可挑的多几十倍）或杠杆。这是另一个项目。
              </Text>
            </Stack>
          </Callout>
          <div style={{ border: `1px solid ${t.stroke.tertiary}`, borderRadius: 6, padding: "8px 12px" }}>
            <Text size="small" tone="secondary">
              你 12 月 14 日晚定的：总目标仍是跑赢全拿美股；A 股卫星留 10%、规则不动；原型定稿后交给其他模型；国家 ETF 的数据进 #406。
            </Text>
          </div>
          <div style={{ border: `1px solid ${t.stroke.tertiary}`, borderRadius: 6, padding: "8px 12px" }}>
            <Text size="small" tone="secondary">
              故事主线：菜单 → 最近十年 → 换算到我们的池子 → 三批因子 → A 股这块钱 → 数据 → 接下来
            </Text>
          </div>
        </Stack>
      </Grid>

      <Divider />

      {/* ---------- 1 菜单 ---------- */}
      <Stack gap={12}>
        <H2>1. 菜单：想多赚几点，要认下多大的偏离</H2>
        <Memo>从拿 16 个集中到拿 1 个，每年只多出 2.6 点，偏离变成 3.6 倍。集中是买收益最贵的办法。</Memo>
        <Stack gap={4}>
          <H3>每年比全市场多几点（绿）和要担的偏离（橙），美国 49 个行业，1931–2015</H3>
          <MenuBars
            max={25}
            rows={[
              { label: "三个因子合成，最强 16 个", gain: 4.8, risk: 5.7, worst: "−8.2 点", focus: true },
              { label: "12−1，最强 16 个", gain: 4.6, risk: 6.9, worst: "−9.3 点" },
              { label: "12−1，最强 16 个，开缩仓", gain: 4.0, risk: 5.6, worst: "−9.2 点" },
              { label: "三个因子合成，最强 5 个", gain: 6.4, risk: 9.1, worst: "−12.6 点" },
              { label: "12−1，最强 5 个", gain: 6.3, risk: 12.2, worst: "−21.8 点" },
              { label: "12−1，最强 3 个", gain: 6.6, risk: 15.2, worst: "−30.1 点" },
              { label: "12−1，最强 1 个", gain: 7.2, risk: 25.0, worst: "−50.5 点" },
            ]}
          />
          <Text size="small" tone="tertiary">
            每月末选、下个月持有、等权，换手按单边 0.05% 收成本。偏离 = 和全市场每年收益之差的波动。三个因子 = 12−1、同月季节性、离一年高点多近，名次等权相加。来源：French 49 个行业月收益和日收益。
          </Text>
        </Stack>
        <Table
          headers={["做法", "每担 1 点偏离多赚", "最长连续落后", "2000–2015：每年多", "2016–2026：每年多"]}
          columnAlign={["left", "right", "right", "right", "right"]}
          rows={[
            ["三个因子合成，最强 16 个", <Num v="0.76" tone="good" box />, "81 个月", "6.19 点", <Num v="−2.10 点" tone="bad" />],
            ["12−1，最强 16 个", "0.64", "113 个月", "4.72 点", <Num v="+0.54 点" />],
            ["12−1，最强 16 个，开缩仓", "0.70", "125 个月", "3.17 点", <Num v="−0.01 点" />],
            ["三个因子合成，最强 5 个", "0.65", "91 个月", "8.19 点", <Num v="−5.40 点" tone="bad" />],
            ["12−1，最强 5 个", "0.53", "138 个月", "5.37 点", <Num v="+1.30 点" />],
            ["12−1，最强 3 个", "0.47", "207 个月", "9.01 点", <Num v="+3.17 点" tone="good" />],
            ["12−1，最强 1 个", <Num v="0.38" tone="bad" />, "259 个月", "3.85 点", <Num v="−0.80 点" tone="bad" />],
          ]}
        />
        <Points
          items={[
            ["稳健的代价", "拿 16 个：最差的一年少 8 到 9 点；最长有 7 到 9 年回不到之前相对全市场的高点。"],
            ["多赚的代价", "拿 1 个：最差的一年少 50 点，相对全市场最深落后 76%，最长落后 21 年。"],
            ["合成值多少", "同样拿 16 个，每担 1 点偏离多赚的从 0.64 到 0.76，最长落后从 113 个月缩到 81 个月。多赚的钱几乎不变，变的是更稳。"],
            ["缩仓规则值多少", "每担 1 点偏离多赚的从 0.64 到 0.70，每年少赚半个点。可开可关。"],
          ]}
        />
        <Relay>这张表最右一列是问题所在。</Relay>
      </Stack>

      {/* ---------- 2 最近十年 ---------- */}
      <Stack gap={12}>
        <H2>2. 最近十年：同样的做法，对全市场都在 0 附近</H2>
        <Memo>2016–2026 年全市场被少数大市值科技股带着走，按行业分散去挑的做法普遍跑不赢。历史上有过更长的落后，所以不能说因子失效了，也不能说它还在。</Memo>
        <Grid columns={2} gap={16} align="start">
          <Table
            headers={["证据", "2016–2026", "读法"]}
            rows={[
              ["12−1 的准确度，美国 49 个行业", "0.013（t 0.6）", "长历史是 0.074"],
              ["12−1 最强 16 个，对全市场", "每年 +0.5 点", "长历史是 +4.6 点"],
              ["三个因子合成，最强 16 个", <Num v="每年 −2.1 点" tone="bad" />, "季节性、离高点这十年都为负"],
              ["12−1 最强 1 个", "每年 −0.8 点，偏离 31 点", "长历史是 +7.2 点"],
              ["第 6 次尝试的集中版（可交易池）", <Num v="每年 +6.6 点" tone="good" />, "t 1.31，主要靠 2022、2026 两年"],
            ]}
          />
          <Points
            items={[
              ["两种可能", "一是强弱这个因子发表多年以后变弱了；二是这十年恰好是按市值加权的指数最难打的十年。现在的数据分不清。"],
              ["历史上的先例", "12−1 最强 16 个在 85 年里最长连续落后 113 个月。十年不赢出现过。"],
              ["对我们的意思", "第 6 次尝试集中版的 +6.6 点不能当作这个因子的正常水平。它买到了油气和半导体两段行情。"],
            ]}
          />
        </Grid>
        <Relay>长历史要打折，最近十年是 0。换到我们的池子上是多少？</Relay>
      </Stack>

      {/* ---------- 3 换算 ---------- */}
      <Stack gap={12}>
        <H2>3. 换算到我们买得到的池子：分散版每年多约 1.5 点，集中版约 2 到 2.5 点</H2>
        <Memo>打两个折：历史数字先乘 0.5；候选从 49 个变成约 15 个、独立的押注从 24 个变成 4 个，再乘约 0.64。</Memo>
        <Table
          headers={["做法", "长历史", "换算以后的期望", "要认下的"]}
          columnAlign={["left", "right", "right", "left"]}
          rows={[
            ["分散：最强的三分之一", "每年多 4.6–4.8 点", <Num v="每年多约 1.5 点" box />, "偏离 7 到 8 点；最差的一年少 10 点上下；可能连续十年不赢"],
            ["集中：最强的 1 到 3 个", "每年多 6.6–7.2 点", <Num v="每年多约 2 到 2.5 点" box />, "偏离 15 到 25 点；最差的一年少 30 到 50 点"],
          ]}
        />
        <Text size="small" tone="tertiary">
          0.64 来自同一条规则在 10 个行业和 49 个行业上的差别（每担 1 点偏离多赚 0.41 对 0.64）。这是粗略的换算，不是检验结果。
        </Text>
        <Relay>因子这一头还有没有余地？</Relay>
      </Stack>

      {/* ---------- 4 三批因子 ---------- */}
      <Stack gap={12}>
        <H2>4. 三批因子：行业层面的盈利、估值、换手都不行，站得住的还是强弱</H2>
        <Memo>你指的方向我照做了：ETF 是行业和成份做出来的，就从行业和成份的财报自己算。结果是盈利动量在两个市场都不过关。</Memo>
        <Table
          headers={["批次", "数据", "验了什么", "结果"]}
          rows={[
            [
              "第一批",
              "美国 49 个行业，1927–2015，价格、市值、账面",
              "强弱一族 4 个、季节性、离高点、估值、低波动、低贝塔、彩票特征、小行业",
              <Text size="small">强弱一族过关；季节性、离高点信息独立（t 7.7、7.4），按单边 0.05% 的成本也过关；其余没有信息</Text>,
            ],
            [
              "第二批",
              "申万一级、二级行业，2002–2019 验收：官方公布的市盈率、市净率、股息率、换手",
              "盈利动量、便宜、股息率、异常换手；强弱和季节性重验",
              <Text size="small">
                <Num v="新因子都不过关" tone="bad" />。盈利动量 t 1.6。季节性重现（t 2.98、2.85）。强弱在一级行业上有（t 2.4），二级行业上没有
              </Text>,
            ],
            [
              "第三批",
              "美国 49 个行业，2010–2026：SEC 的 34.7 万份公司季报、年报",
              "盈利动量：成份公司净利润的同比变化 ÷ 净资产",
              <Text size="small">
                <Num v="不过关" tone="bad" />。准确度 0.017（t 1.4），2016–2020 年为负；和 12−1 合起来反而更差
              </Text>,
            ],
          ]}
        />
        <Points
          items={[
            ["现在因子库里有什么", "12−1（或同族的 12−7）；季节性、离高点（配角，让结果更稳）；缩仓规则（开关）。"],
            ["还没试的", "基金发行热度、基金份额变化、美股行业领先 A 股同主题、隔夜收益。我对它们的把握在 20% 到 40%，而且就算过关，量级也改变不了上面的结论。"],
          ]}
        />
        <Relay>美股族这一头就是这样。A 股那块钱呢？</Relay>
      </Stack>

      {/* ---------- 5 A 股这块钱 ---------- */}
      <Stack gap={12}>
        <H2>5. A 股这块钱：留一成当保险；想把它做快、做大的三种改法都没过线</H2>
        <Memo>它是一张期权：多数年份小亏，大行情那一年多赚。21 年里有 12 年是少的，平均每年多 0.55 点，全靠 2006、2007、2015 三年。</Memo>
        <Grid columns="3fr 2fr" gap={16} align="start">
          <Stack gap={4}>
            <H3>卫星占组合 10% 时，A 股这部分每年让组合多（绿）或少（橙）几点，2006–2026</H3>
            <YearBars data={SLEEVE_YEARS} />
            <Text size="small" tone="tertiary">
              横轴：年份（06 = 2006）。纵轴：组合的点。来源：第 5 次尝试的卫星规则原样的成交，由卫星占三成的结果按比例折算，没有扣成本。2006–2015 是指数口径，当年大多买不到。
            </Text>
          </Stack>
          <Table
            headers={["年份", "让组合", "结论"]}
            columnAlign={["left", "right", "left"]}
            rows={[
              ["平常的年份，平均", "少 0.25 点", "保费"],
              ["反弹之后又跌回去（2010、2013、2019、2023）", <Num v="少 0.9 到 1.9 点" tone="bad" />, "保费最贵的年份"],
              ["大行情（2006、2007、2015）", <Num v="多 4.4 到 6.9 点" tone="good" box />, "它存在的理由"],
              ["2016–2026 平均", "少约 0.1 点", "这十一年没有来过大行情"],
            ]}
          />
        </Grid>
        <Stack gap={4}>
          <H3>三份钱（试探仓 10%、主仓 20%、确认以后加码 20%）在合成行情上：事先的四条线过了两条</H3>
          <Table
            headers={["行情", "对照（现在的做法）", "三份钱", "事先的线", "结果"]}
            columnAlign={["left", "right", "right", "left", "left"]}
            rows={[
              ["深跌后尖底：反弹那 180 天", "+1.8 点", <Num v="+4.0 点" tone="good" />, "至少多 1.5 点", <Verdict v="过" tone="good" />],
              ["没有方向：每年", "−1.6 点", <Num v="−2.1 点" tone="bad" box />, "亏的不超过 1.5 点", <Verdict v="没过" tone="bad" />],
              ["熊市里的反弹：两年合计", "−7.1 点", <Num v="−7.7 点" tone="bad" box />, "亏的不超过 5 点", <Verdict v="没过" tone="bad" />],
              ["两年大牛市后尖顶：整段每年", "+4.2 点", <Num v="+6.8 点" tone="good" />, "不比对照差", <Verdict v="过" tone="good" />],
              ["一年牛市后尖顶：整段每年", "+2.3 点", <Num v="+3.3 点" tone="good" />, "不比对照差", <Verdict v="过" tone="good" />],
            ]}
          />
          <Text size="small" tone="tertiary">
            造出来的行情，不含任何历史数据；每种 30 个随机种子的中位数，单位是组合的点。两种确认（看市场、看盈利）结果没有差别，表里是看市场。没过的两条，对照自己也没过。
          </Text>
        </Stack>
        <Grid columns={2} gap={16} align="start">
          <Stack gap={4}>
            <H3>比美股强一大截的行情：33 个市场和沪深300 对照，1999–2026</H3>
            <Table
              headers={["", "33 个市场", "沪深300", "结论"]}
              columnAlign={["left", "right", "right", "left"]}
              rows={[
                ["每个市场每十年几段", "1.15", "1.45", "次数差不多"],
                ["一段持续（中位）", "448 个交易日", <Num v="238 个交易日" tone="bad" />, "A 股的短一半"],
                ["晚五个月进场时已经走完", "48%", "42%", "一半已经走完"],
                ["见顶后 40 天跌回", "−10%", <Num v="−22%" tone="bad" />, "A 股的顶尖一倍"],
                ["在上涨段里的日子", "31%", "20%", "多数日子在跑输美股"],
              ]}
            />
            <Text size="small" tone="tertiary">
              一段 = 相对全拿美股从低点涨 43% 以上。来源：在美国上市的 iShares 国家和地区 ETF 复权价（只有活下来的）；沪深300 全收益，2005 年起。
            </Text>
          </Stack>
          <Points
            items={[
              ["试探仓", "只看 20 天、不等一年涨幅高过美股。同样 10% 的钱，尖底的反弹段赚 2.8 点，之前的下跌段亏 2.8 点。进得早和少挨假信号不能同时要。"],
              ["确认以后加码", "只在牛市里是正的，其余六种行情每年多亏 0.3 到 0.6 点。它只是在牛市里多放钱。"],
              ["波动放大就缩仓", "赚的亏的一起缩一到两成，相当于把仓位调小。"],
              ["大行情来得成片", "90 段里 78 段集中在 2000–2003、2008–2010、2020–2025 三波；2011–2019 九年只有 10 段。"],
              ["这三种改法不要重做", "换尺子、加码、放大，都只是把同一张期权买大或买小。"],
            ]}
          />
        </Grid>
        <Relay>这一轮用了哪些数据。</Relay>
      </Stack>

      {/* ---------- 6 数据 ---------- */}
      <Stack gap={12}>
        <H2>6. 数据：自己找到了四份能用的；你给的那个站用不上</H2>
        <Table
          headers={["数据", "来源", "结论"]}
          rows={[
            ["申万行业月度分析表，2000–2026", "申万宏源研究官网", <Verdict v="用了" tone="good" />],
            ["美国公司季报、年报，2009–2026", "SEC 公开数据集（5.4 GB）", <Verdict v="用了" tone="good" />],
            ["美国行业日收益、行业划分", "French 数据库", <Verdict v="用了" tone="good" />],
            ["33 个国家和地区 ETF 的日线，1999–2026", "Yahoo Finance", <Verdict v="用了" tone="good" />],
            ["lishenqi.vip", "只看了公开页面：A 股财务和估值的会员学习站，是最新一期和近五年的快照，没有可回放的长历史", <Verdict v="不需要扫码" />],
            ["网上转存的 Compustat 财务数据", "付费数据的转存，许可不清楚", <Verdict v="没有用" tone="bad" />],
          ]}
        />
        <Relay>接下来怎么走。</Relay>
      </Stack>

      {/* ---------- 7 接下来 ---------- */}
      <Stack gap={12}>
        <H2>7. 接下来：交给其他模型细化和交叉验算；目标和约束放掉哪一个仍然要你定</H2>
        <Memo>继续挖因子的边际已经很低。真正卡住的是“只做场内基金”和“大幅跑赢全拿美股”这两条不能同时满足。</Memo>
        <Table
          headers={["工作包", "做什么", "现在到哪了"]}
          rows={[
            ["W1 因子卡评估器", "另一个模型再写一套，把第一批的 10 张卡逐项对一遍", <Verdict v="有第一套" />],
            ["W2、W3 剩下的因子卡", "美股行业领先 A 股同主题、隔夜收益；基金发行热度、份额变化（要补数据）", <Verdict v="没做" />],
            ["W4 组合层", "把原型第 6 节的规则写成引擎；A 股模块直接用已有的卫星，占 10%", <Verdict v="没做" />],
            ["W5 可交易池上的对账", "因子库定下来以后只跑一次，分阶段对账，结果交你决定进不进模拟盘", <Verdict v="没做" />],
            ["W6 复核", "只读复核每张卡和引擎；把三份钱的合成行情用自己的实现重算一遍", <Verdict v="没做" />],
            ["W7 A 股卫星的对账", "每年把这 10% 的实际保费和第 5 节的表对照；一年少 2 点以上先查原因", <Verdict v="没做" />],
          ]}
        />
        <Grid columns={3} gap={12} align="stretch">
          <Card>
            <CardHeader trailing={<Pill size="sm" active>我的建议</Pill>}>① 接受小幅</CardHeader>
            <CardBody>
              <Points
                items={[
                  ["做什么", "分散版：三个因子合成，拿最强的三分之一，缩仓规则做开关；加一成 A 股卫星。在 2016 年起的可交易池上跑一次，分阶段对账。"],
                  ["期望", "每年多约 1.5 点。"],
                  ["代价", "“大幅跑赢”这个目标放下；可能连续多年不赢。"],
                ]}
              />
            </CardBody>
          </Card>
          <Card>
            <CardHeader trailing={<Pill size="sm">可选</Pill>}>② 接受集中</CardHeader>
            <CardBody>
              <Points
                items={[
                  ["做什么", "只拿最强的 1 到 3 只。"],
                  ["期望", "每年多 2 到 2.5 点；实际可能是 +10，也可能是 −10。"],
                  ["代价", "单年少 30 到 50 点；长历史上最长 20 年回不到相对高点。"],
                ]}
              />
            </CardBody>
          </Card>
          <Card>
            <CardHeader trailing={<Pill size="sm">另一个项目</Pill>}>③ 放开约束</CardHeader>
            <CardBody>
              <Points
                items={[
                  ["做什么", "个股，或者杠杆。"],
                  ["为什么", "同一条规则，候选从 10 个到 49 个，每担 1 点偏离多赚的从 0.41 到 0.64。个股有几千只。"],
                  ["代价", "超出现合同；数据、执行、风控都要重来。"],
                ]}
              />
            </CardBody>
          </Card>
        </Grid>
      </Stack>

      <Callout tone="warning" title="我不确定的地方">
        <Stack gap={6}>
          <Text>
            <Text weight="semibold">最近十年怎么读</Text>：是因子变弱，还是按市值加权的指数恰好最难打，我分不清。前者的话 1.5 点也拿不到。
          </Text>
          <Text>
            <Text weight="semibold">换算是粗略的</Text>：两个折扣是我按规则和一组对照定的，不是量出来的。
          </Text>
          <Text>
            <Text weight="semibold">A 股这份保险值不值</Text>：取决于大行情多久来一次。上一次是 2015 年，下一次什么时候来，数据回答不了。
          </Text>
          <Text>
            <Text weight="semibold">只有一套实现</Text>：因子卡、菜单和三份钱都是我一个人算的。独立复核重跑过结果，但还没有第二个模型用自己的代码验过。
          </Text>
        </Stack>
      </Callout>

      <Card collapsible defaultOpen={false}>
        <CardHeader>明细：第一批的 10 张因子卡（美国 49 个行业，1927–2015）</CardHeader>
        <CardBody>
          <Table
            headers={["因子", "准确度", "t", "三段（1927–62 / 1963–99 / 2000–15）", "扣掉 12−1 以后的 t", "A 股指数池", "每月换掉", "留出段 2016–2026"]}
            columnAlign={["left", "right", "right", "left", "right", "right", "right", "right"]}
            rows={[
              ["12−1 强弱", "0.074", "8.67", "0.080 / 0.083 / 0.040", "—", "0.064", "17.6%", "0.013"],
              ["12−7", "0.066", "8.62", "0.068 / 0.078 / 0.030", "2.02", "0.075", "24.2%", "0.014"],
              ["离一年高点多近", "0.062", "7.41", "0.053 / 0.081 / 0.039", "4.65", "0.070", "34.9%", "−0.008"],
              ["同月季节性", "0.049", "7.74", "0.053 / 0.050 / 0.036", "7.51", "0.029", "64.6%", "−0.005"],
              ["残差强弱", "0.047", "7.68", "0.058 / 0.052 / 0.014", "0.78", "0.070", "24.8%", "0.021"],
              ["低波动", "0.019", "2.03", "0.024 / 0.022 / 0.000", "2.20", "0.024", "4.5%", "−0.034"],
              ["低贝塔", "0.012", "1.19", "0.011 / 0.012 / 0.014", "1.36", "0.047", "3.5%", "−0.044"],
              ["彩票特征", "0.008", "1.07", "0.025 / −0.007 / 0.006", "1.68", "−0.029", "45.4%", "−0.036"],
              ["行业估值", "0.002", "0.33", "−0.007 / 0.009 / 0.007", "0.53", "没有数据", "1.7%", "0.002"],
              ["小行业", "−0.005", "−0.71", "−0.017 / −0.014 / 0.041", "0.02", "没有数据", "1.4%", "−0.013"],
            ]}
          />
        </CardBody>
      </Card>

      <Card collapsible defaultOpen={false}>
        <CardHeader>工程用：登记、运行和文件</CardHeader>
        <CardBody>
          <Points
            items={[
              ["登记都早于运行", "D60 fea2220d；D61 a534d0ff；D62 7dd298a2；D63 01997210；D64 dd8cdc71。"],
              ["D61 跑了两次", "第一次用的申万数据缺 5 个月（官网的月末日期表漏了），补齐后重跑，结论相同，两次的输出都留着。"],
              ["D64 只做了一半", "合成行情跑了一次；事先的线没过，按登记没有在国家 ETF 池上跑规则，只数了行情的回合。"],
              ["文件", "原型 operations/planning/2026-12-14-d59-v7-prototype.md；运行记录在 operations/work_logs/，12 月 14 日的四份是 d60、d61-d63、d53-misses、d64；代码 scripts/preflight_v7/。"],
              ["检查", "v7 一共 120 项构造数据检查，每个登记的信号和引擎都查了“砍掉未来、过去不变”。"],
              ["独立复核", "第 5 次尝试、第 6 次尝试、D64 各一次，结论都是部分符合：没有发现未来函数，指出的问题写进了对应的记录。"],
              ["分支", "代码和记录 cursor/v7-direction-two-versions-812e（#407）；数据 cursor/v7-research-data-812e（#406）。建议先合 #406。"],
            ]}
          />
        </CardBody>
      </Card>
    </Stack>
  );
}
