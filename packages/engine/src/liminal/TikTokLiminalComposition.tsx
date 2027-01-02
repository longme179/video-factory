import React, { useEffect, useMemo, useRef } from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Video,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  EasBroadcastCard,
  TikTokLiminalHudLayer,
  Win95Dialog,
} from "./TikTokLiminalOverlays";
import type { LiminalCue, LiminalPuppetLayer, LiminalSceneEntry, LiminalStudioTimeline } from "./types";

function parseHexRgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "").trim();
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  const n = parseInt(full.slice(0, 6) || "000000", 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function lerpColorHex(a: string, b: string, u: number): string {
  const t = Math.max(0, Math.min(1, u));
  const [r1, g1, b1] = parseHexRgb(a);
  const [r2, g2, b2] = parseHexRgb(b);
  const r = Math.round(r1 + (r2 - r1) * t);
  const g = Math.round(g1 + (g2 - g1) * t);
  const bl = Math.round(b1 + (b2 - b1) * t);
  return `rgb(${r}, ${g}, ${bl})`;
}

const FastNoiseOverlay: React.FC<{ frame: number; opacity: number }> = ({ frame, opacity }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    const img = ctx.createImageData(c.width, c.height);
    const d = img.data;
    let s = ((frame + 17) * 2654435761) >>> 0;
    for (let i = 0; i < d.length; i += 4) {
      s ^= s << 13;
      s ^= s >>> 17;
      s ^= s << 5;
      const v = 90 + (((s & 0xff) + ((s >>> 8) & 0xff)) >> 2);
      d[i] = v;
      d[i + 1] = v;
      d[i + 2] = v;
      d[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }, [frame]);

  return (
    <canvas
      ref={ref}
      width={270}
      height={480}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        mixBlendMode: "overlay",
        opacity,
        pointerEvents: "none",
        zIndex: 48,
      }}
    />
  );
};

const PuppetLayerView: React.FC<{
  layer: LiminalPuppetLayer;
  sceneTimeS: number;
  frame: number;
}> = ({ layer, sceneTimeS, frame }) => {
  if (layer.appear_s !== undefined && sceneTimeS < layer.appear_s) return null;
  if (layer.disappear_s !== undefined && sceneTimeS > layer.disappear_s) return null;

  const baseScale = layer.scale ?? 1.0;
  const peakScale = layer.scale_peak ?? baseScale * 1.32;
  let pulseBoost = 0;
  for (const pt of layer.pulse_times_s || []) {
    const dt = sceneTimeS - pt;
    if (dt >= 0 && dt < 0.45) {
      pulseBoost = Math.max(pulseBoost, Math.sin((dt / 0.45) * Math.PI));
    }
  }
  const curScale = baseScale + (peakScale - baseScale) * pulseBoost;

  const thrashActive =
    (layer.thrash_hz ?? 0) > 0 && sceneTimeS >= (layer.thrash_start_s ?? 0);
  const copies = thrashActive && layer.motion_echo ? 4 : 1;

  return (
    <>
      {Array.from({ length: copies }).map((_, idx) => {
        const fLag = frame - idx;
        const tLag = fLag / 30;
        const hz = layer.thrash_hz ?? 0;
        const jitterRot = thrashActive
          ? Math.sin(tLag * hz * Math.PI * 2) * 14 + Math.cos(tLag * hz * 1.7 * Math.PI * 2) * 7
          : 0;
        const jitterX = thrashActive ? Math.sin(tLag * hz * 2.1 * Math.PI * 2) * 18 : 0;
        const op = idx === 0 ? 1 : Math.max(0.14, 0.45 - idx * 0.11);

        return (
          <Img
            key={idx}
            src={staticFile(layer.src)}
            style={{
              position: "absolute",
              left: `${layer.x_pct ?? 50}%`,
              top: `${layer.y_pct ?? 50}%`,
              transform: `translate(-50%, -50%) translateX(${jitterX.toFixed(1)}px) scale(${curScale.toFixed(3)}) rotate(${jitterRot.toFixed(1)}deg)`,
              opacity: op,
              mixBlendMode: layer.blend_mode || "normal",
              zIndex: layer.z_index ?? 10,
              maxWidth: "100%",
              maxHeight: "100%",
              objectFit: "contain",
              pointerEvents: "none",
            }}
          />
        );
      })}
    </>
  );
};

const LiminalCaptionBar: React.FC<{ cue: LiminalCue; nowSec: number }> = ({ cue, nowSec }) => {
  const styleKind = cue.style || "yellow_analog";
  const pos = cue.position || (styleKind === "archive_caption" ? "below_box" : "bottom");

  const posStyle: React.CSSProperties =
    pos === "top"
      ? { top: 200 }
      : pos === "center"
        ? { top: 0, bottom: 0, alignItems: "center" }
        : pos === "above_phone"
          ? { bottom: 600 }
          : pos === "below_box"
            ? { bottom: 320 }
            : { bottom: 420 };

  const words = cue.text.split(/\s+/).filter(Boolean);
  const progress = Math.max(
    0,
    Math.min(0.999, (nowSec - cue.start) / Math.max(0.15, cue.end - cue.start))
  );
  const activeIdx = Math.floor(progress * words.length);

  const fontFamily =
    styleKind === "archive_caption"
      ? "'Space Grotesk', sans-serif"
      : styleKind === "whisper"
        ? "'Playfair Display', Georgia, serif"
        : "'Montserrat', sans-serif";

  const color =
    styleKind === "yellow_analog"
      ? "#FFE600"
      : styleKind === "red_taunt"
        ? "#DC2626"
        : styleKind === "archive_caption"
          ? "#1F2937"
          : "#FFFFFF";

  return (
    <div
      style={{
        position: "absolute",
        left: 52,
        right: 52,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 45,
        ...posStyle,
      }}
    >
      <div
        style={{
          maxWidth: 940,
          textAlign: "center",
          fontFamily,
          fontSize: styleKind === "archive_caption" ? 34 : styleKind === "red_taunt" ? 58 : 48,
          fontWeight: styleKind === "archive_caption" ? 600 : 900,
          fontStyle: styleKind === "whisper" ? "italic" : "normal",
          lineHeight: 1.2,
          color,
          WebkitTextStroke: styleKind === "archive_caption" ? "0px transparent" : "3px #050508",
          paintOrder: "stroke fill",
          textShadow:
            styleKind === "archive_caption"
              ? "0 0 10px rgba(255,255,255,0.85)"
              : "0 4px 16px rgba(0,0,0,0.96)",
        }}
      >
        {styleKind === "karaoke_vn"
          ? words.map((w, i) => (
              <React.Fragment key={i}>
                {i > 0 ? " " : ""}
                <span style={{ color: i === activeIdx ? "#FFE047" : "#FFFFFF" }}>{w}</span>
              </React.Fragment>
            ))
          : cue.text}
      </div>
    </div>
  );
};

const SceneCanvas: React.FC<{
  scene: LiminalSceneEntry;
  sceneTimeS: number;
  sceneDurS: number;
  nowSec: number;
  frame: number;
}> = ({ scene, sceneTimeS, sceneDurS, nowSec, frame }) => {
  const u = Math.max(0, Math.min(1, sceneTimeS / Math.max(0.05, sceneDurS)));
  const bgColor = scene.bg_ramp_to_color
    ? lerpColorHex(scene.bg_color || "#0A0A0A", scene.bg_ramp_to_color, u)
    : scene.bg_color || (scene.crt_black_lift ? "#242229" : "#000000");

  const kbScale = scene.ken_burns
    ? interpolate(u, [0, 1], [scene.ken_burns[0], scene.ken_burns[1]])
    : 1.0;

  const isScreamBookend =
    scene.kind === "scream_loop" &&
    (sceneTimeS <= (scene.scream_head_s ?? 0.4) ||
      sceneTimeS >= sceneDurS - (scene.scream_tail_s ?? 0.6));

  const isBlinking =
    scene.kind === "scream_loop" &&
    (scene.blink_times_s || []).some((bt) => Math.abs(sceneTimeS - bt) < 0.09);

  const stageFilterParts: string[] = [];
  if (scene.bloom_glow) stageFilterParts.push("brightness(1.06) contrast(1.08) saturate(1.16)");
  if (isScreamBookend) stageFilterParts.push("contrast(260%) saturate(220%) hue-rotate(-14deg)");
  const stageFilter = stageFilterParts.join(" ") || undefined;

  const renderInner = () => {
    if (scene.kind === "eas_broadcast") {
      return (
        <EasBroadcastCard
          header={scene.eas_header}
          title={scene.eas_title}
          lines={scene.eas_lines}
          theme={scene.eas_theme}
        />
      );
    }

    if (scene.kind === "win95_analog") {
      return (
        <AbsoluteFill
          style={{
            backgroundColor: scene.bg_color || "#0000FF",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Win95Dialog
            title={scene.win95_title}
            body={scene.win95_body}
            buttons={scene.win95_buttons}
          >
            {scene.win95_image_src && (
              <Img
                src={staticFile(scene.win95_image_src)}
                style={{
                  width: 520,
                  height: 520,
                  objectFit: "cover",
                  border: "3px solid #404040",
                }}
              />
            )}
          </Win95Dialog>
        </AbsoluteFill>
      );
    }

    if (scene.kind === "blackout_card") {
      const activeLines = (scene.card_lines || []).filter((l) => sceneTimeS >= l.start_s);
      return (
        <AbsoluteFill
          style={{
            backgroundColor: bgColor,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: "160px 80px",
            gap: 28,
          }}
        >
          {activeLines.map((l, i) => (
            <div
              key={i}
              style={{
                fontFamily:
                  l.font === "mono"
                    ? "'JetBrains Mono', monospace"
                    : l.font === "serif"
                      ? "'Playfair Display', Georgia, serif"
                      : "'Montserrat', sans-serif",
                fontSize: l.font === "impact" ? 64 : 44,
                fontWeight: l.font === "mono" ? 700 : 900,
                color: l.color || "#E5E7EB",
                textAlign: "center",
                letterSpacing: l.font === "mono" ? 1.5 : 0.6,
                lineHeight: 1.25,
              }}
            >
              {l.text}
            </div>
          ))}
        </AbsoluteFill>
      );
    }

    if (scene.kind === "scream_loop") {
      const activeImg = isScreamBookend
        ? scene.scream_image_src || scene.calm_image_src
        : isBlinking
          ? scene.blink_image_src || scene.calm_image_src
          : scene.calm_image_src;
      const shakeX = isScreamBookend ? Math.sin(frame * 2.9) * 24 : Math.sin(frame * 0.25) * 1.5;
      const shakeY = isScreamBookend ? Math.cos(frame * 3.4) * 22 : Math.cos(frame * 0.21) * 1.5;
      return (
        <AbsoluteFill
          style={{
            backgroundColor: isScreamBookend ? "#2A0010" : scene.bg_color || "#C80000",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            overflow: "hidden",
          }}
        >
          {activeImg ? (
            <Img
              src={staticFile(activeImg)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `translate(${shakeX.toFixed(1)}px, ${shakeY.toFixed(1)}px) scale(${isScreamBookend ? 1.16 : kbScale.toFixed(3)})`,
              }}
            />
          ) : (
            <div
              style={{
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: isScreamBookend ? 120 : 54,
                fontWeight: 900,
                color: isScreamBookend ? "#FF0055" : "#110000",
                transform: `translate(${shakeX.toFixed(1)}px, ${shakeY.toFixed(1)}px)`,
              }}
            >
              {isScreamBookend ? "👁️  👁️" : "◉ _ ◉"}
            </div>
          )}
        </AbsoluteFill>
      );
    }

    // Default: cutout_puppet | dreamcore_montage
    return (
      <AbsoluteFill style={{ backgroundColor: bgColor, overflow: "hidden" }}>
        {scene.bg_src &&
          (scene.bg_is_video ? (
            <Video
              src={staticFile(scene.bg_src)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `scale(${kbScale.toFixed(4)})`,
              }}
            />
          ) : (
            <Img
              src={staticFile(scene.bg_src)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `scale(${kbScale.toFixed(4)})`,
              }}
            />
          ))}

        {(scene.layers || []).map((layer, i) => (
          <PuppetLayerView key={i} layer={layer} sceneTimeS={sceneTimeS} frame={frame} />
        ))}

        {/* 4th-Wall Glass Fracture PNGs strictly ABOVE the creature & backdrop (Doctor Nowhere TOE1!) */}
        {(scene.glass_cracks || [])
          .filter((g) => sceneTimeS >= g.appear_s)
          .map((g, i) => (
            <Img
              key={i}
              src={staticFile(g.src)}
              style={{
                position: "absolute",
                inset: 0,
                width: "100%",
                height: "100%",
                objectFit: "cover",
                mixBlendMode: "screen",
                pointerEvents: "none",
                zIndex: 28 + i,
              }}
            />
          ))}
      </AbsoluteFill>
    );
  };

  const framed = scene.frame_box === "square_1_1" || scene.frame_box === "retro_4_3";
  const boxW = 920;
  const boxH = scene.frame_box === "retro_4_3" ? 690 : 920;

  return (
    <AbsoluteFill style={{ backgroundColor: framed ? scene.bg_color || "#000000" : bgColor }}>
      {framed ? (
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "46%",
            width: boxW,
            transform: "translate(-50%, -50%)",
          }}
        >
          <div
            style={{
              position: "relative",
              width: boxW,
              height: boxH,
              overflow: "hidden",
              filter: stageFilter,
              boxShadow: "0 16px 48px rgba(0,0,0,0.65)",
            }}
          >
            {renderInner()}
          </div>
          {scene.archive_filename && (
            <div
              style={{
                marginTop: 10,
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 21,
                color: "rgba(120,124,132,0.85)",
              }}
            >
              {scene.archive_filename}
            </div>
          )}
        </div>
      ) : (
        <AbsoluteFill style={{ filter: stageFilter }}>{renderInner()}</AbsoluteFill>
      )}

      {scene.scanlines && (
        <AbsoluteFill
          style={{
            backgroundImage:
              "repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0px, rgba(0,0,0,0.22) 2px, transparent 2px, transparent 4px)",
            opacity: 0.48,
            pointerEvents: "none",
            zIndex: 42,
          }}
        />
      )}

      {scene.crt_black_lift && (
        <AbsoluteFill
          style={{
            backgroundColor: "rgba(36, 34, 41, 0.14)",
            mixBlendMode: "lighten",
            pointerEvents: "none",
            zIndex: 43,
          }}
        />
      )}

      <TikTokLiminalHudLayer bundle={scene.overlays} nowSec={nowSec} />
    </AbsoluteFill>
  );
};

export const TikTokLiminalComposition: React.FC<{ timeline: LiminalStudioTimeline }> = ({
  timeline,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / (fps || timeline.fps || 30);

  const activeScene = useMemo(() => {
    return (
      timeline.scenes.find((s) => nowSec >= s.start_s && nowSec < s.end_s) ||
      timeline.scenes[timeline.scenes.length - 1]
    );
  }, [timeline.scenes, nowSec]);

  const activeCue = useMemo(() => {
    return (
      (timeline.cues || []).find((c) => nowSec >= c.start && nowSec <= c.end) || null
    );
  }, [timeline.cues, nowSec]);

  const sceneTimeS = activeScene ? Math.max(0, nowSec - activeScene.start_s) : 0;
  const sceneDurS = activeScene ? Math.max(0.1, activeScene.end_s - activeScene.start_s) : 1;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {timeline.audioSrc && <Audio src={staticFile(timeline.audioSrc)} />}

      {activeScene && (
        <SceneCanvas
          scene={activeScene}
          sceneTimeS={sceneTimeS}
          sceneDurS={sceneDurS}
          nowSec={nowSec}
          frame={frame}
        />
      )}

      {(activeScene?.film_grain ?? 0) > 0.001 && (
        <FastNoiseOverlay frame={frame} opacity={activeScene?.film_grain ?? 0.08} />
      )}

      {activeCue && <LiminalCaptionBar cue={activeCue} nowSec={nowSec} />}

      {timeline.showWatermark && timeline.channelHandle && (
        <div
          style={{
            position: "absolute",
            top: 96,
            right: 40,
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 22,
            fontWeight: 700,
            color: "rgba(255,255,255,0.48)",
            textShadow: "0 2px 6px rgba(0,0,0,0.9)",
            pointerEvents: "none",
            zIndex: 50,
          }}
        >
          {timeline.channelHandle}
        </div>
      )}
    </AbsoluteFill>
  );
};
