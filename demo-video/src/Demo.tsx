import { AbsoluteFill, IFrame, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import data from "./data.json";

// Scene lengths in frames at 30 fps.
const S = { title: 105, inbox: 210, review: 390, ddq: 255, results: 240 };
export const TOTAL = S.title + S.inbox + S.review + S.ddq + S.results;

const font = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", system-ui, sans-serif';
const C = { bg: "#f5f5f7", text: "#1d1d1f", dim: "#6e6e73", blue: "#0071e3", green: "#1a7a33", orange: "#9a5200", red: "#c4001a", card: "#ffffff" };
const ease = (t: number) => 1 - Math.pow(1 - t, 3);   // ease-out, no overshoot
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const prog = (f: number, a: number, b: number) => ease(interpolate(f, [a, b], [0, 1], clamp));
const fmt = (n: number) => Math.round(n).toLocaleString("en-GB");

const Fade: React.FC<{ children: React.ReactNode; at?: number; dur?: number; y?: number; style?: React.CSSProperties }> = ({ children, at = 0, dur = 18, y = 16, style }) => {
  const f = useCurrentFrame();
  const p = prog(f, at, at + dur);
  return <div style={{ opacity: p, transform: `translateY(${(1 - p) * y}px)`, ...style }}>{children}</div>;
};
const Scene: React.FC<{ children: React.ReactNode; len: number }> = ({ children, len }) => {
  const f = useCurrentFrame();
  const out = interpolate(f, [len - 10, len], [1, 0], clamp);
  return <AbsoluteFill style={{ background: C.bg, fontFamily: font, color: C.text, opacity: out }}>{children}</AbsoluteFill>;
};
const Caption: React.FC<{ children: React.ReactNode; at: number }> = ({ children, at }) => (
  <Fade at={at} style={{ position: "absolute", left: 0, right: 0, bottom: 64, textAlign: "center", fontSize: 40, fontWeight: 600, letterSpacing: "-0.02em" }}>{children}</Fade>
);
const Eyebrow: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div style={{ fontSize: 26, color: C.dim, fontWeight: 500, letterSpacing: "0.01em", marginBottom: 14 }}>{children}</div>
);

const Title = () => (
  <Scene len={S.title}>
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", textAlign: "center" }}>
      <Fade><div style={{ fontSize: 118, fontWeight: 700, letterSpacing: "-0.04em" }}>ESG Collector</div></Fade>
      <Fade at={14}><div style={{ fontSize: 46, color: C.dim, marginTop: 18, letterSpacing: "-0.01em" }}>Messy portfolio data in. Approved numbers out.</div></Fade>
      <Fade at={34}><div style={{ fontSize: 26, color: C.dim, marginTop: 60 }}>Fictional companies and numbers. A demo project.</div></Fade>
    </AbsoluteFill>
  </Scene>
);

const kindOf = (n: string) => (n.endsWith(".xlsx") ? "Excel" : n.endsWith(".csv") ? "CSV" : n.endsWith(".txt") ? "Email text" : "PDF");

const Inbox = () => {
  const f = useCurrentFrame();
  const count = (to: number, a: number, b: number) => Math.round(to * prog(f, a, b));
  return (
    <Scene len={S.inbox}>
      <div style={{ position: "absolute", left: 120, top: 100, width: 880 }}>
        <Fade><Eyebrow>1. Read every file</Eyebrow></Fade>
        <Fade><div style={{ fontSize: 56, fontWeight: 700, letterSpacing: "-0.03em", marginBottom: 32 }}>Twelve companies, mixed formats.</div></Fade>
        {data.files.map((n, i) => {
          const skipped = n.endsWith(".pdf");
          return (
            <Fade key={n} at={10 + i * 4} dur={14} y={10}>
              <div style={{ display: "flex", justifyContent: "space-between", background: C.card, borderRadius: 14, padding: "9px 20px", marginBottom: 7, fontSize: 24, boxShadow: "0 1px 2px rgba(0,0,0,.05)" }}>
                <span style={{ letterSpacing: "-0.01em" }}>{n}</span>
                <span style={{ color: skipped ? C.orange : C.dim, fontWeight: skipped ? 600 : 400 }}>{skipped ? "Not read yet (PDF)" : kindOf(n)}</span>
              </div>
            </Fade>
          );
        })}
      </div>
      <div style={{ position: "absolute", right: 120, top: 220, width: 560 }}>
        <Fade at={70}><Stat n={fmt(count(data.n_values_read, 70, 110))} label="values read, each tied to its file and cell" /></Fade>
        <Fade at={95}><Stat n={fmt(count(data.n_issues, 95, 125))} label={`problems flagged, ${data.n_blocking} of them blocking`} color={C.orange} /></Fade>
        <Fade at={120}><Stat n={fmt(count(data.n_followups, 120, 150))} label={`follow-up questions drafted for ${data.n_follow_companies} companies`} /></Fade>
      </div>
    </Scene>
  );
};
const Stat: React.FC<{ n: string; label: string; color?: string }> = ({ n, label, color = C.text }) => (
  <div style={{ marginBottom: 44 }}>
    <div style={{ fontSize: 120, fontWeight: 700, letterSpacing: "-0.04em", lineHeight: 1, color, fontVariantNumeric: "tabular-nums" }}>{n}</div>
    <div style={{ fontSize: 30, color: C.dim, marginTop: 6, letterSpacing: "-0.01em" }}>{label}</div>
  </div>
);

// The real review page, embedded. Scaled to fit; the browser chrome is decoration only.
const Page: React.FC<{ query: string; opacity?: number }> = ({ query, opacity = 1 }) => (
  <IFrame src={staticFile("review.html") + query} style={{ position: "absolute", left: 0, top: 0, width: 1440, height: 810, border: 0, opacity, background: "#f5f5f7" }} />
);

const Review = () => {
  const f = useCurrentFrame();
  const calder = encodeURIComponent("Calder Logistics");
  const swap1 = prog(f, 130, 150);     // Alder -> Calder
  const swap2 = prog(f, 255, 270);     // Calder unconfirmed -> confirmed
  const scale = 1.0;
  const enter = prog(f, 0, 24);
  return (
    <Scene len={S.review}>
      <div style={{ position: "absolute", left: 160, top: 36, width: 1600, height: 900, transform: `translateY(${(1 - enter) * 30}px) scale(${scale})`, opacity: enter, borderRadius: 22, overflow: "hidden", background: "#fff", boxShadow: "0 30px 80px rgba(0,0,0,.18), 0 0 0 1px rgba(0,0,0,.06)" }}>
        <div style={{ height: 40, background: "#ececef", display: "flex", alignItems: "center", gap: 9, padding: "0 16px" }}>
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => <i key={c} style={{ width: 13, height: 13, borderRadius: 7, background: c, display: "block" }} />)}
          <span style={{ marginLeft: 18, fontSize: 16, color: C.dim }}>out/review.html</span>
        </div>
        <div style={{ position: "relative", width: 1600, height: 860, overflow: "hidden" }}>
          <div style={{ position: "absolute", left: 0, top: 0, width: 1440, height: 810, transform: "scale(1.111)", transformOrigin: "top left" }}>
            <Page query="?co=Alder%20Freight&scheme=light" opacity={1 - swap1} />
            <Page query={`?co=${calder}&scheme=light`} opacity={swap1 * (1 - swap2)} />
            <Page query={`?co=${calder}&scheme=light&confirm=${encodeURIComponent("Calder Logistics|scope1")}`} opacity={swap2} />
          </div>
        </div>
      </div>
      {f < 120 && <Caption at={20}>Blocked values stay out of the totals.</Caption>}
      {f >= 120 && f < 250 && <Caption at={124}>Every flag shows its evidence: file, cell, and why.</Caption>}
      {f >= 250 && <Caption at={254}>Confirm one, and the totals update: Scope 1 {fmt(data.scope1_total)} to {fmt(data.scope1_after)} tCO2e.</Caption>}
    </Scene>
  );
};

const short = (s: string) => (s.length > 260 ? s.slice(0, 257).trimEnd() + "..." : s);
const Ddq = () => {
  const q = data.ddq_before.rows[0], a = data.ddq_after.rows[0];
  return (
    <Scene len={S.ddq}>
      <div style={{ position: "absolute", left: 120, right: 120, top: 90 }}>
        <Fade><Eyebrow>2. Feed the DDQ Copilot</Eyebrow></Fade>
        <Fade><div style={{ fontSize: 56, fontWeight: 700, letterSpacing: "-0.03em" }}>Same question. Same DDQ code.</div></Fade>
        <Fade at={10}><div style={{ fontSize: 34, color: C.dim, margin: "18px 0 40px" }}>"{q.question}"</div></Fade>
        <div style={{ display: "flex", gap: 40 }}>
          <Fade at={30} style={{ flex: 1 }}>
            <div style={{ background: C.card, borderRadius: 24, padding: 40, minHeight: 360, boxShadow: "0 1px 2px rgba(0,0,0,.05)" }}>
              <div style={{ fontSize: 26, fontWeight: 600, color: C.red }}>Before: marked {q.status}, but wrong</div>
              <div style={{ fontSize: 30, marginTop: 20, lineHeight: 1.4 }}>{short(q.answer)}</div>
              <div style={{ fontSize: 24, color: C.dim, marginTop: 24 }}>A policy sentence, not a figure.</div>
            </div>
          </Fade>
          <Fade at={75} style={{ flex: 1 }}>
            <div style={{ background: C.card, borderRadius: 24, padding: 40, minHeight: 360, boxShadow: "0 1px 2px rgba(0,0,0,.05)" }}>
              <div style={{ fontSize: 26, fontWeight: 600, color: C.green }}>After: {a.status}, and correct</div>
              <div style={{ fontSize: 30, marginTop: 20, lineHeight: 1.4 }}>{short(a.answer)}</div>
              <div style={{ fontSize: 24, color: C.dim, marginTop: 24 }}>Cites the collector's approved figures.</div>
            </div>
          </Fade>
        </div>
      </div>
      <Caption at={120}>{data.ddq_before.ready_and_correct} of {data.ddq_before.n} ESG questions ready and correct, then {data.ddq_after.ready_and_correct} of {data.ddq_after.n}.</Caption>
    </Scene>
  );
};

const Results = () => (
  <Scene len={S.results}>
    <div style={{ position: "absolute", left: 120, right: 120, top: 100 }}>
      <Fade><Eyebrow>3. Measured, with limits</Eyebrow></Fade>
      <Fade><div style={{ fontSize: 56, fontWeight: 700, letterSpacing: "-0.03em", marginBottom: 56 }}>On the fictional data</div></Fade>
      <div style={{ display: "flex", gap: 36 }}>
        {[
          [`${Math.round(data.extraction * 100)}%`, "of values read correctly"],
          [`${Math.round(data.recall * 100)}%`, `of ${data.n_planted} planted problems caught`],
          [`${data.unsafe} of ${data.n_published}`, "blocked values published"],
        ].map(([n, l], i) => (
          <Fade key={l} at={14 + i * 14} style={{ flex: 1 }}>
            <div style={{ background: C.card, borderRadius: 24, padding: "36px 40px", boxShadow: "0 1px 2px rgba(0,0,0,.05)" }}>
              <div style={{ fontSize: 92, fontWeight: 700, letterSpacing: "-0.04em", lineHeight: 1 }}>{n}</div>
              <div style={{ fontSize: 28, color: C.dim, marginTop: 10 }}>{l}</div>
            </div>
          </Fade>
        ))}
      </div>
      <Fade at={80}>
        <div style={{ marginTop: 64, fontSize: 32, lineHeight: 1.45, maxWidth: 1400 }}>
          I generated this data and wrote these checks, so the scores are optimistic. They show the plumbing works, not how it will do on real company files. PDFs are not read yet.
        </div>
      </Fade>
      <Fade at={120}><div style={{ marginTop: 40, fontSize: 28, color: C.dim }}>Next: real returns from a handful of companies, and PDF extraction.</div></Fade>
    </div>
  </Scene>
);

export const Demo = () => (
  <AbsoluteFill style={{ background: C.bg }}>
    <Sequence from={0} durationInFrames={S.title}><Title /></Sequence>
    <Sequence from={S.title} durationInFrames={S.inbox}><Inbox /></Sequence>
    <Sequence from={S.title + S.inbox} durationInFrames={S.review}><Review /></Sequence>
    <Sequence from={S.title + S.inbox + S.review} durationInFrames={S.ddq}><Ddq /></Sequence>
    <Sequence from={S.title + S.inbox + S.review + S.ddq} durationInFrames={S.results}><Results /></Sequence>
  </AbsoluteFill>
);
