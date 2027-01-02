import React from "react";
import { Composition, Still } from "remotion";
import "@fontsource/montserrat/700.css";
import "@fontsource/montserrat/700-italic.css";
import "@fontsource/montserrat/800.css";
import "@fontsource/montserrat/900.css";
import "@fontsource/space-grotesk/600.css";
import "@fontsource/space-grotesk/700.css";
import "@fontsource/jetbrains-mono/700.css";
import type { ResolvedTimeline } from "@vf/schema";
import { PfpMidnightMascot, PfpObsidianEmblem } from "./branding/ChannelAvatars";
import { Blocky3DComposition } from "./blocky3d/Blocky3DComposition";
import type { Blocky3DTimeline } from "./blocky3d/types";
import { CloudAcademyComposition } from "./cloud/CloudAcademyComposition";
import type { CloudAcademyTimeline } from "./cloud/CloudAcademyComposition";
import { CampusStoryComposition } from "./campus/CampusStoryComposition";
import type { CampusStoryTimeline } from "./campus/CampusStoryComposition";
import { ThreeCampusComposition } from "./three_studio/ThreeCampusComposition";
import type { ThreeStudioTimeline } from "./three_studio/types";
import { TikTokLiminalComposition } from "./liminal/TikTokLiminalComposition";
import type { LiminalStudioTimeline } from "./liminal/types";
import { HcmueTrailerComposition } from "./hcmue_trailer/HcmueTrailerComposition";
import { SaigonPrismEdit } from "./prism_edit/SaigonPrismEdit";
import { PRISM_FPS, PRISM_HEIGHT, PRISM_TOTAL_FRAMES, PRISM_WIDTH } from "./prism_edit/prismTimeline";
import {
  TRAILER_COLDOPEN_TOTAL_FRAMES,
  TRAILER_FPS,
  TRAILER_HEIGHT,
  TRAILER_HOOKB_TOTAL_FRAMES,
  TRAILER_TOTAL_FRAMES,
  TRAILER_WIDTH,
} from "./hcmue_trailer/directorTimeline";
import { EpisodeComposition } from "./EpisodeComposition";
import { LabSimComposition } from "./lab/LabSimComposition";
import type { LabTimeline } from "./lab/types";
import { WealthMachineComposition } from "./wealth/WealthMachineComposition";
import type { WealthTimeline } from "./wealth/types";
import activeTimeline from "./active-timeline.json";
import activeLabTimeline from "./active-lab-timeline.json";
import activeWealthTimeline from "./active-wealth-timeline.json";
import activeBlocky3DTimeline from "./active-blocky3d-timeline.json";
import activeCloudTimeline from "./active-cloud-timeline.json";
import activeCampusTimeline from "./active-campus-timeline.json";
import activeThreeTimeline from "./active-three-timeline.json";
import activeLiminalTimeline from "./active-liminal-timeline.json";

const timelineData = activeTimeline as unknown as ResolvedTimeline;
const labTimelineData = activeLabTimeline as unknown as LabTimeline;
const wealthTimelineData = activeWealthTimeline as unknown as WealthTimeline;
const blocky3DTimelineData = activeBlocky3DTimeline as unknown as Blocky3DTimeline;
const cloudTimelineData = activeCloudTimeline as unknown as CloudAcademyTimeline;
const campusTimelineData = activeCampusTimeline as unknown as CampusStoryTimeline;
const threeTimelineData = activeThreeTimeline as unknown as ThreeStudioTimeline;
const liminalTimelineData = activeLiminalTimeline as unknown as LiminalStudioTimeline;

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="EpisodeVideo"
        component={EpisodeComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(60, timelineData.durationInFrames || 600)}
        fps={timelineData.fps || 60}
        width={timelineData.width || 1080}
        height={timelineData.height || 1920}
        defaultProps={{
          timeline: timelineData,
        }}
      />
      <Composition
        id="LabSimVideo"
        component={LabSimComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(60, labTimelineData.durationInFrames || 600)}
        fps={labTimelineData.fps || 60}
        width={labTimelineData.width || 1080}
        height={labTimelineData.height || 1920}
        defaultProps={{
          timeline: labTimelineData,
        }}
      />
      <Composition
        id="WealthMachineVideo"
        component={WealthMachineComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(60, wealthTimelineData.durationInFrames || 600)}
        fps={wealthTimelineData.fps || 60}
        width={wealthTimelineData.width || 1080}
        height={wealthTimelineData.height || 1920}
        defaultProps={{
          timeline: wealthTimelineData,
        }}
      />
      <Composition
        id="Blocky3DVideo"
        component={Blocky3DComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(30, blocky3DTimelineData.durationInFrames || 300)}
        fps={blocky3DTimelineData.fps || 30}
        width={blocky3DTimelineData.width || 1080}
        height={blocky3DTimelineData.height || 1920}
        defaultProps={{
          timeline: blocky3DTimelineData,
        }}
      />
      <Composition
        id="CloudAcademyVideo"
        component={CloudAcademyComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(24, cloudTimelineData.total_frames || 240)}
        fps={cloudTimelineData.fps || 24}
        width={cloudTimelineData.width || 1080}
        height={cloudTimelineData.height || 1920}
        defaultProps={{
          timeline: cloudTimelineData,
        }}
      />
      <Composition
        id="CampusStoryVideo"
        component={CampusStoryComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(24, campusTimelineData.total_frames || 240)}
        fps={campusTimelineData.fps || 24}
        width={campusTimelineData.width || 1080}
        height={campusTimelineData.height || 1920}
        defaultProps={{
          timeline: campusTimelineData,
        }}
      />
      <Composition
        id="ThreeCampusStudio"
        component={ThreeCampusComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(30, threeTimelineData.total_frames || 300)}
        fps={threeTimelineData.fps || 30}
        width={threeTimelineData.width || 1080}
        height={threeTimelineData.height || 1920}
        defaultProps={{
          timeline: threeTimelineData,
        }}
      />
      <Composition
        id="TikTokLiminalStudio"
        component={TikTokLiminalComposition as unknown as React.ComponentType<Record<string, unknown>>}
        durationInFrames={Math.max(30, liminalTimelineData.total_frames || 120)}
        fps={liminalTimelineData.fps || 30}
        width={liminalTimelineData.width || 1080}
        height={liminalTimelineData.height || 1920}
        defaultProps={{
          timeline: liminalTimelineData,
        }}
      />
      <Composition
        id="HcmueIncursionTrailer"
        component={HcmueTrailerComposition}
        durationInFrames={TRAILER_TOTAL_FRAMES}
        fps={TRAILER_FPS}
        width={TRAILER_WIDTH}
        height={TRAILER_HEIGHT}
        defaultProps={{ variant: "original" as const }}
      />
      <Composition
        id="HcmueIncursionTrailerHookB"
        component={HcmueTrailerComposition}
        durationInFrames={TRAILER_HOOKB_TOTAL_FRAMES}
        fps={TRAILER_FPS}
        width={TRAILER_WIDTH}
        height={TRAILER_HEIGHT}
        defaultProps={{ variant: "hookB" as const }}
      />
      <Composition
        id="HcmueIncursionTrailerColdOpen"
        component={HcmueTrailerComposition}
        durationInFrames={TRAILER_COLDOPEN_TOTAL_FRAMES}
        fps={TRAILER_FPS}
        width={TRAILER_WIDTH}
        height={TRAILER_HEIGHT}
        defaultProps={{ variant: "coldOpen" as const }}
      />
      <Composition
        id="SaigonPrismEdit"
        component={SaigonPrismEdit}
        durationInFrames={PRISM_TOTAL_FRAMES}
        fps={PRISM_FPS}
        width={PRISM_WIDTH}
        height={PRISM_HEIGHT}
      />
      <Still id="PfpObsidianEmblem" component={PfpObsidianEmblem} width={1080} height={1080} />
      <Still id="PfpMidnightMascot" component={PfpMidnightMascot} width={1080} height={1080} />
    </>
  );
};
