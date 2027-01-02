import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type {
  BlackCensorBoxSpec,
  HeldPhoneSpec,
  IosRuleBannerSpec,
  LiminalOverlayBundle,
  VhsCamcorderHudSpec,
  WeirdcoreTextItem,
} from "./types";

const FONT_STACKS: Record<string, string> = {
  mono: "'JetBrains Mono', 'Courier New', monospace",
  serif: "'Playfair Display', 'Liberation Serif', Georgia, serif",
  sans: "'Montserrat', 'Space Grotesk', sans-serif",
  impact: "'Montserrat', Impact, sans-serif",
};

/**
 * TikTok Safe-Zone iOS Notification / Rule Banner (y=138px, modeled on @dontskiprule1 1.1M views).
 * Slides in smoothly with spring physics and triggers visually right on the iOS ping SFX.
 */
export const IosRuleBanner: React.FC<{ spec: IosRuleBannerSpec; nowSec: number }> = ({
  spec,
  nowSec,
}) => {
  const { fps } = useVideoConfig();
  const startS = spec.start_s ?? 0;
  const durS = spec.duration_s ?? 5.5;
  if (nowSec < startS || nowSec > startS + durS) return null;

  const localFrame = Math.max(0, Math.round((nowSec - startS) * fps));
  const enter = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 240, mass: 0.6 },
  });
  const exitT = startS + durS - nowSec;
  const exitOp = exitT < 0.35 ? Math.max(0, exitT / 0.35) : 1;
  const translateY = interpolate(enter, [0, 1], [-140, 0]);

  const isCall = spec.variant === "call";
  const isAlert = spec.variant === "alert";
  const accent = isAlert ? "#EF4444" : isCall ? "#22C55E" : "#38BDF8";

  return (
    <div
      style={{
        position: "absolute",
        top: 176,
        left: 44,
        right: 44,
        transform: `translateY(${translateY.toFixed(1)}px)`,
        opacity: exitOp,
        pointerEvents: "none",
        zIndex: 40,
      }}
    >
      <div
        style={{
          background: isAlert
            ? "linear-gradient(135deg, rgba(64,10,14,0.95) 0%, rgba(28,6,8,0.96) 100%)"
            : "linear-gradient(135deg, rgba(24,28,38,0.92) 0%, rgba(14,17,24,0.94) 100%)",
          border: `2px solid ${accent}88`,
          borderRadius: 28,
          padding: "20px 26px",
          boxShadow: "0 18px 42px rgba(0,0,0,0.72), inset 0 1px 0 rgba(255,255,255,0.14)",
          backdropFilter: "blur(14px)",
          display: "flex",
          alignItems: "center",
          gap: 18,
        }}
      >
        <div
          style={{
            width: 58,
            height: 58,
            borderRadius: 16,
            background: `${accent}26`,
            border: `2px solid ${accent}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 30,
            flexShrink: 0,
            color: "#FFFFFF",
            fontWeight: 900,
            fontFamily: FONT_STACKS.mono,
          }}
        >
          {spec.icon || (isCall ? "📞" : isAlert ? "!" : "💬")}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginBottom: 4,
            }}
          >
            <span
              style={{
                fontFamily: FONT_STACKS.sans,
                fontSize: 22,
                fontWeight: 800,
                letterSpacing: 1.1,
                textTransform: "uppercase",
                color: accent,
              }}
            >
              {spec.app_label || (isCall ? "CUỘC GỌI ĐẾN" : isAlert ? "CẢNH BÁO KHẨN" : "SỐ LẠ")}
            </span>
            <span
              style={{
                fontFamily: FONT_STACKS.mono,
                fontSize: 20,
                color: "rgba(255,255,255,0.58)",
              }}
            >
              {spec.time_label || "bây giờ"}
            </span>
          </div>
          <div
            style={{
              fontFamily: FONT_STACKS.sans,
              fontSize: 31,
              fontWeight: 900,
              lineHeight: 1.18,
              color: "#FFFFFF",
              textShadow: "0 2px 8px rgba(0,0,0,0.8)",
            }}
          >
            {spec.title}
          </div>
          {spec.subtitle && (
            <div
              style={{
                fontFamily: FONT_STACKS.sans,
                fontSize: 25,
                fontWeight: 700,
                lineHeight: 1.24,
                color: "rgba(235,242,255,0.88)",
                marginTop: 4,
              }}
            >
              {spec.subtitle}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

/**
 * First-Person Held Smartphone HUD anchored at bottom-center (y=72..97%),
 * leaving TikTok's right action icons (x>910) & caption zone cleanly clear.
 */
export const HeldPhoneHud: React.FC<{ spec: HeldPhoneSpec; nowSec: number }> = ({
  spec,
  nowSec,
}) => {
  const frame = useCurrentFrame();
  const swayX = Math.sin(frame * 0.045) * 3.2;
  const swayY = Math.cos(frame * 0.062) * 2.5;
  const activeCall =
    spec.incoming_call &&
    nowSec >= (spec.incoming_call.start_s ?? 0) &&
    nowSec <= (spec.incoming_call.end_s ?? 9999);

  const visibleMsgs = spec.messages
    .filter((m) => (m.at_s ?? 0) <= nowSec)
    .slice(-3);

  return (
    <div
      style={{
        position: "absolute",
        bottom: 0,
        left: "50%",
        width: 560,
        transform: `translateX(-50%) translate(${swayX.toFixed(1)}px, ${swayY.toFixed(1)}px)`,
        pointerEvents: "none",
        zIndex: 35,
      }}
    >
      <div
        style={{
          background: "linear-gradient(180deg, #111521 0%, #090C14 100%)",
          border: "8px solid #1E2433",
          borderBottom: "none",
          borderTopLeftRadius: 46,
          borderTopRightRadius: 46,
          padding: "20px 24px 340px 24px",
          boxShadow: "0 -14px 48px rgba(0,0,0,0.82), 0 0 28px rgba(80,150,255,0.16)",
        }}
      >
        {/* Dynamic island + status bar */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 14,
            fontFamily: FONT_STACKS.mono,
            fontSize: 21,
            color: "rgba(255,255,255,0.86)",
          }}
        >
          <span style={{ fontWeight: 700 }}>{spec.clock}</span>
          <div
            style={{
              width: 112,
              height: 22,
              borderRadius: 12,
              backgroundColor: "#040508",
              border: "1px solid rgba(255,255,255,0.12)",
            }}
          />
          <span style={{ color: (spec.battery_pct ?? 18) <= 15 ? "#EF4444" : "#E5E7EB" }}>
            {spec.signal_bars === 0 ? "SOS" : "4G"} · {spec.battery_pct ?? 18}%
          </span>
        </div>

        {activeCall && spec.incoming_call ? (
          <div
            style={{
              background: "radial-gradient(circle at 50% 20%, rgba(34,197,94,0.22), rgba(10,14,22,0.92))",
              border: "1.5px solid rgba(34,197,94,0.55)",
              borderRadius: 22,
              padding: "24px 20px",
              textAlign: "center",
            }}
          >
            <div
              style={{
                fontFamily: FONT_STACKS.sans,
                fontSize: 22,
                fontWeight: 700,
                color: "#86EFAC",
                letterSpacing: 1.4,
                textTransform: "uppercase",
              }}
            >
              {spec.incoming_call.status || "ĐANG GỌI..."}
            </div>
            <div
              style={{
                fontFamily: FONT_STACKS.sans,
                fontSize: 38,
                fontWeight: 900,
                color: "#FFFFFF",
                marginTop: 6,
              }}
            >
              {spec.incoming_call.caller}
            </div>
          </div>
        ) : (
          <div>
            <div
              style={{
                fontFamily: FONT_STACKS.mono,
                fontSize: 20,
                color: "rgba(180,196,226,0.72)",
                textAlign: "center",
                paddingBottom: 10,
                marginBottom: 12,
                borderBottom: "1px solid rgba(255,255,255,0.10)",
              }}
            >
              {spec.sender || "Số Không Xác Định"}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {visibleMsgs.map((m, idx) => {
                const isSelf = m.sender === "self";
                return (
                  <div
                    key={idx}
                    style={{
                      alignSelf: isSelf ? "flex-end" : "flex-start",
                      maxWidth: "90%",
                      backgroundColor: m.highlight
                        ? "rgba(185,28,28,0.88)"
                        : isSelf
                          ? "rgba(37,99,235,0.88)"
                          : "rgba(36,44,62,0.92)",
                      border: m.highlight
                        ? "1.5px solid #FCA5A5"
                        : "1px solid rgba(255,255,255,0.12)",
                      borderRadius: 18,
                      padding: "11px 16px",
                      fontFamily: FONT_STACKS.sans,
                      fontSize: 23,
                      fontWeight: m.highlight ? 800 : 700,
                      lineHeight: 1.24,
                      color: "#FFFFFF",
                    }}
                  >
                    {m.text}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

/**
 * 1989–1998 Camcorder / CCTV VHS HUD (`10/17/1989 HH:MM:SS:FF` + optional 4:3 mask & scanlines).
 */
export const VhsCamcorderHud: React.FC<{ spec: VhsCamcorderHudSpec; nowSec: number }> = ({
  spec,
  nowSec,
}) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  const totalSec = (spec.time_start_s ?? 61410) + nowSec;
  const hh = Math.floor(totalSec / 3600) % 24;
  const mm = Math.floor(totalSec / 60) % 60;
  const ss = Math.floor(totalSec) % 60;
  const ff = Math.floor((totalSec - Math.floor(totalSec)) * (fps || 30));
  const pad2 = (n: number) => String(n).padStart(2, "0");
  const clockStr = `${pad2(hh)}:${pad2(mm)}:${pad2(ss)}:${pad2(ff)}`;
  const blink = Math.floor(frame / Math.max(1, Math.round((fps || 30) * 0.55))) % 2 === 0;

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 32 }}>
      {spec.scanlines !== false && (
        <AbsoluteFill
          style={{
            backgroundImage:
              "repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0px, rgba(0,0,0,0.22) 2px, rgba(255,255,255,0.02) 2px, rgba(255,255,255,0.02) 4px)",
            opacity: 0.52,
          }}
        />
      )}
      {spec.aspect_4_3 && (
        <>
          <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 220, backgroundColor: "#000000" }} />
          <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 220, backgroundColor: "#000000" }} />
        </>
      )}
      <div
        style={{
          position: "absolute",
          top: spec.aspect_4_3 ? 252 : 120,
          left: 48,
          right: 48,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          fontFamily: FONT_STACKS.mono,
          color: "rgba(244,248,255,0.92)",
          textShadow: "2px 2px 0 rgba(0,0,0,0.95), -1px 0 3px rgba(255,40,40,0.45), 1px 0 3px rgba(40,220,255,0.45)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 30, fontWeight: 700 }}>
          {spec.show_rec !== false && (
            <span
              style={{
                width: 18,
                height: 18,
                borderRadius: "50%",
                backgroundColor: blink ? "#EF4444" : "rgba(239,68,68,0.18)",
                boxShadow: blink ? "0 0 12px #EF4444" : "none",
                display: "inline-block",
              }}
            />
          )}
          <span>{spec.label || "PLAY ▶ SP"}</span>
        </div>
        <div style={{ textAlign: "right", fontSize: 28, fontWeight: 700, lineHeight: 1.25 }}>
          <div>{spec.date}</div>
          <div>{clockStr}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * Weirdcore / Dreamcore floating or stacked repetitive text cues.
 */
export const WeirdcoreTextLayer: React.FC<{ items: WeirdcoreTextItem[]; nowSec: number }> = ({
  items,
  nowSec,
}) => {
  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 36 }}>
      {items.map((it, idx) => {
        if (it.start_s !== undefined && nowSec < it.start_s) return null;
        if (it.end_s !== undefined && nowSec > it.end_s) return null;
        const count = Math.max(1, Math.min(14, it.repeat ?? 1));
        const col = it.color || "#FFFFFF";
        return (
          <div
            key={idx}
            style={{
              position: "absolute",
              left: `${it.x_pct}%`,
              top: `${it.y_pct}%`,
              transform: "translate(-50%, -50%)",
              fontFamily: FONT_STACKS[it.font || "serif"],
              fontSize: it.size_px ?? 42,
              fontWeight: it.font === "impact" ? 900 : 700,
              color: col,
              lineHeight: 1.12,
              textAlign: "center",
              textShadow: it.glow
                ? `0 0 18px ${col}, 0 3px 10px rgba(0,0,0,0.95)`
                : "0 3px 10px rgba(0,0,0,0.92)",
              whiteSpace: "pre-wrap",
            }}
          >
            {Array.from({ length: count }).map((_, k) => (
              <div key={k}>{it.text}</div>
            ))}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/**
 * Mandela Catalogue opaque dark censor square obscuring a face or doorway.
 */
export const BlackCensorBox: React.FC<{ spec: BlackCensorBoxSpec; nowSec: number }> = ({
  spec,
  nowSec,
}) => {
  if (spec.start_s !== undefined && nowSec < spec.start_s) return null;
  if (spec.end_s !== undefined && nowSec > spec.end_s) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: `${spec.x_pct}%`,
        top: `${spec.y_pct}%`,
        width: `${spec.w_pct}%`,
        height: `${spec.h_pct}%`,
        transform: "translate(-50%, -50%)",
        backgroundColor: spec.color || "#16161b",
        pointerEvents: "none",
        zIndex: 34,
      }}
    />
  );
};

/**
 * Local 58 style Emergency Alert System / Hijack Signal screen.
 */
export const EasBroadcastCard: React.FC<{
  header?: string;
  title?: string;
  lines?: string[];
  theme?: "black" | "crimson" | "blue" | "hijack_inverted";
}> = ({ header, title, lines = [], theme = "black" }) => {
  const bg =
    theme === "crimson"
      ? "#5E0402"
      : theme === "blue"
        ? "#0B1678"
        : theme === "hijack_inverted"
          ? "#E5E7EB"
          : "#05060B";
  const fg = theme === "hijack_inverted" ? "#09090B" : "#F3F4F6";
  const barBg = theme === "hijack_inverted" ? "#09090B" : "#F3F4F6";
  const barFg = theme === "hijack_inverted" ? "#F3F4F6" : bg;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: bg,
        color: fg,
        padding: "210px 76px 260px 76px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        fontFamily: FONT_STACKS.mono,
      }}
    >
      {header && (
        <div
          style={{
            backgroundColor: barBg,
            color: barFg,
            fontSize: 44,
            fontWeight: 900,
            letterSpacing: 3.5,
            padding: "14px 24px",
            textAlign: "center",
            textTransform: "uppercase",
            marginBottom: 36,
          }}
        >
          {header}
        </div>
      )}
      {title && (
        <div
          style={{
            fontSize: 62,
            fontWeight: 900,
            letterSpacing: 2.5,
            textAlign: "center",
            textTransform: "uppercase",
            marginBottom: 46,
            lineHeight: 1.15,
            textShadow: theme === "hijack_inverted" ? "none" : "2px 0 4px rgba(255,40,40,0.45), -2px 0 4px rgba(40,220,255,0.45)",
          }}
        >
          {title}
        </div>
      )}
      <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
        {lines.map((ln, idx) => (
          <div
            key={idx}
            style={{
              fontSize: 44,
              fontWeight: 800,
              lineHeight: 1.32,
              textAlign: "center",
              letterSpacing: 1.1,
              textWrap: "balance" as const,
            }}
          >
            {ln}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/**
 * Retro Windows 95 "System Message" dialog (modeled on @its_hellson 8.3M Smile Dog).
 */
export const Win95Dialog: React.FC<{
  title?: string;
  body?: string;
  buttons?: [string, string];
  children?: React.ReactNode;
}> = ({ title = "System Message", body = "", buttons = ["Yes", "No"], children }) => {
  return (
    <div
      style={{
        width: 820,
        backgroundColor: "#C0C0C0",
        borderTop: "4px solid #FFFFFF",
        borderLeft: "4px solid #FFFFFF",
        borderRight: "4px solid #404040",
        borderBottom: "4px solid #404040",
        boxShadow: "12px 12px 0 rgba(0,0,0,0.55)",
        fontFamily: FONT_STACKS.mono,
      }}
    >
      <div
        style={{
          background: "linear-gradient(90deg, #000080 0%, #1084D0 100%)",
          color: "#FFFFFF",
          padding: "10px 16px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          fontSize: 28,
          fontWeight: 800,
        }}
      >
        <span>{title}</span>
        <span
          style={{
            backgroundColor: "#C0C0C0",
            color: "#000000",
            borderTop: "2px solid #FFF",
            borderLeft: "2px solid #FFF",
            borderRight: "2px solid #404040",
            borderBottom: "2px solid #404040",
            padding: "0px 10px",
            fontSize: 24,
          }}
        >
          X
        </span>
      </div>
      <div style={{ padding: "28px 28px 24px 28px", textAlign: "center" }}>
        {children}
        {body && (
          <div
            style={{
              fontSize: 32,
              fontWeight: 700,
              color: "#111111",
              lineHeight: 1.3,
              marginTop: children ? 22 : 6,
              marginBottom: 28,
            }}
          >
            {body}
          </div>
        )}
        <div style={{ display: "flex", justifyContent: "center", gap: 36 }}>
          {buttons.map((b, i) => (
            <div
              key={i}
              style={{
                minWidth: 160,
                padding: "10px 26px",
                backgroundColor: "#C0C0C0",
                borderTop: "3px solid #FFFFFF",
                borderLeft: "3px solid #FFFFFF",
                borderRight: "3px solid #404040",
                borderBottom: "3px solid #404040",
                color: "#000000",
                fontSize: 28,
                fontWeight: 800,
              }}
            >
              {b}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

/**
 * Unified overlay bundle mountable inside BOTH `ThreeCampusComposition` and `TikTokLiminalComposition`.
 */
export const TikTokLiminalHudLayer: React.FC<{
  bundle?: LiminalOverlayBundle | null;
  nowSec: number;
}> = ({ bundle, nowSec }) => {
  if (!bundle) return null;
  return (
    <>
      {bundle.black_censor_box && <BlackCensorBox spec={bundle.black_censor_box} nowSec={nowSec} />}
      {bundle.vhs_hud && <VhsCamcorderHud spec={bundle.vhs_hud} nowSec={nowSec} />}
      {bundle.weirdcore_text && bundle.weirdcore_text.length > 0 && (
        <WeirdcoreTextLayer items={bundle.weirdcore_text} nowSec={nowSec} />
      )}
      {bundle.held_phone && <HeldPhoneHud spec={bundle.held_phone} nowSec={nowSec} />}
      {bundle.ios_rule_banner && <IosRuleBanner spec={bundle.ios_rule_banner} nowSec={nowSec} />}
    </>
  );
};
