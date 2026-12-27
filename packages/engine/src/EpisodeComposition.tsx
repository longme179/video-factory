import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { ResolvedTimeline } from "@vf/schema";
import { getTheme } from "./themes";
import { CinematicOverlay, SceneTransitionWrapper } from "./vfx";
import { WordHighlightCaption } from "./captions/WordHighlightCaption";
import { ParallaxExterior } from "./scenes/ParallaxExterior";
import { DossierCard } from "./scenes/DossierCard";
import { TacticalGeoMap } from "./scenes/TacticalGeoMap";
import { ArchiveFlashback } from "./scenes/ArchiveFlashback";
import { CutawayStage } from "./scenes/CutawayStage";
import { ActionInsert } from "./scenes/ActionInsert";
import { EditorialLab } from "./scenes/EditorialLab";
import { SubwayPlatform } from "./scenes/SubwayPlatform";

interface EpisodeCompositionProps {
  timeline: ResolvedTimeline;
}

export const EpisodeComposition: React.FC<EpisodeCompositionProps> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const theme = getTheme(timeline.theme);
  const currentTimeSec = frame / fps;

  return (
    <AbsoluteFill style={{ backgroundColor: theme.bgDark }}>
      {/* Mastered 4-Stem Audio (-13 LUFS) */}
      {timeline.audioSrc && <Audio src={staticFile(timeline.audioSrc)} />}

      {/* Sequenced 2D Vector Scenes Resolved from TriggerWords */}
      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={scene.durationInFrames}
          name={`${scene.id} (${scene.archetype})`}
        >
          <SceneRenderer
            scene={scene}
            globalFrame={frame}
            fps={fps}
            width={width}
            height={height}
            theme={theme}
            timeline={timeline}
          />
        </Sequence>
      ))}

      {/* Global Vignette + Channel Watermark */}
      <CinematicOverlay channelHandle={timeline.channelHandle} width={width} height={height} />

      {/* DreadLore-style Lower-Third Word-Highlighted Captions */}
      <WordHighlightCaption
        words={timeline.words}
        currentTimeSec={currentTimeSec}
        accentColor={theme.accentCaption}
      />
    </AbsoluteFill>
  );
};

interface SceneRendererProps {
  scene: ResolvedTimeline["scenes"][number];
  globalFrame: number;
  fps: number;
  width: number;
  height: number;
  theme: ReturnType<typeof getTheme>;
  timeline: ResolvedTimeline;
}

const SceneRenderer: React.FC<SceneRendererProps> = ({
  scene,
  globalFrame,
  fps,
  width,
  height,
  theme,
  timeline,
}) => {
  const localFrame = Math.max(0, globalFrame - scene.startFrame);

  let content: React.ReactNode = null;
  switch (scene.archetype) {
    case "parallax-exterior":
      content = (
        <ParallaxExterior
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          mascotSkin={timeline.mascotSkin}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
    case "dossier-card":
      content = (
        <DossierCard
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
    case "tactical-geo-map":
      content = (
        <TacticalGeoMap
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          props={scene.props}
        />
      );
      break;
    case "archive-flashback":
      content = (
        <ArchiveFlashback
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          props={scene.props}
        />
      );
      break;
    case "cutaway-stage":
      content = (
        <CutawayStage
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          mascotSkin={timeline.mascotSkin}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
    case "action-insert":
      content = (
        <ActionInsert
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
    case "editorial-lab":
      content = (
        <EditorialLab
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
    case "subway-platform":
      content = (
        <SubwayPlatform
          localFrame={localFrame}
          globalFrame={globalFrame}
          durationInFrames={scene.durationInFrames}
          fps={fps}
          width={width}
          height={height}
          theme={theme}
          events={timeline.events}
          props={scene.props}
        />
      );
      break;
  }

  return (
    <SceneTransitionWrapper
      localFrame={localFrame}
      durationInFrames={scene.durationInFrames}
      transitionIn={scene.transitionIn}
    >
      {content}
    </SceneTransitionWrapper>
  );
};
