import type { ThemeId } from "@vf/schema";

export interface ThemePalette {
  id: ThemeId;
  label: string;
  bgDark: string;
  bgMid: string;
  bgLight: string;
  surface: string;
  accentPrimary: string;
  accentSecondary: string;
  accentDanger: string;
  accentCaption: string;
  textPrimary: string;
  textMuted: string;
  inkStroke: string;
  gridColor: string;
  archiveBg: string;
  archiveInk: string;
  archiveAccent: string;
}

export const THEMES: Record<ThemeId, ThemePalette> = {
  "dark-science": {
    id: "dark-science",
    label: "DARK SCIENCE",
    bgDark: "#030A14",
    bgMid: "#091E36",
    bgLight: "#123C5C",
    surface: "#0B1626",
    accentPrimary: "#2EE6D6",
    accentSecondary: "#F59E0B",
    accentDanger: "#FF4F64",
    accentCaption: "#FF5266",
    textPrimary: "#F4F8FC",
    textMuted: "#8AA8C7",
    inkStroke: "#060B12",
    gridColor: "rgba(46, 230, 214, 0.14)",
    archiveBg: "#071C2E",
    archiveInk: "#D9F7F4",
    archiveAccent: "#FF5266",
  },
  "folklore-horror": {
    id: "folklore-horror",
    label: "FOLKLORE HORROR",
    bgDark: "#090814",
    bgMid: "#1E1633",
    bgLight: "#5B2C4E",
    surface: "#12101F",
    accentPrimary: "#F4B860",
    accentSecondary: "#E85D3F",
    accentDanger: "#E84A5F",
    accentCaption: "#FF5266",
    textPrimary: "#FAF6EE",
    textMuted: "#B7A99A",
    inkStroke: "#0A090F",
    gridColor: "rgba(232, 93, 63, 0.14)",
    archiveBg: "#DECBA4",
    archiveInk: "#1B150E",
    archiveAccent: "#D93829",
  },
  "historical-archive": {
    id: "historical-archive",
    label: "HISTORICAL ARCHIVE",
    bgDark: "#0D1117",
    bgMid: "#1E2936",
    bgLight: "#3B4E63",
    surface: "#151C24",
    accentPrimary: "#D4A359",
    accentSecondary: "#7FB3D5",
    accentDanger: "#D94848",
    accentCaption: "#F05454",
    textPrimary: "#F2EFE9",
    textMuted: "#9BA8B4",
    inkStroke: "#0B0E12",
    gridColor: "rgba(212, 163, 89, 0.14)",
    archiveBg: "#E6DCC6",
    archiveInk: "#1D1B18",
    archiveAccent: "#C83E37",
  },
  "true-crime": {
    id: "true-crime",
    label: "CASE FILE",
    bgDark: "#08090C",
    bgMid: "#171C24",
    bgLight: "#2B3442",
    surface: "#11151B",
    accentPrimary: "#EAB308",
    accentSecondary: "#94A3B8",
    accentDanger: "#EF4444",
    accentCaption: "#FF4D4F",
    textPrimary: "#F8FAFC",
    textMuted: "#94A3B8",
    inkStroke: "#050608",
    gridColor: "rgba(234, 179, 8, 0.13)",
    archiveBg: "#E3D5B8",
    archiveInk: "#181512",
    archiveAccent: "#DC2626",
  },
  "warm-editorial": {
    id: "warm-editorial",
    label: "EDITORIAL SCIENCE",
    bgDark: "#141022",
    bgMid: "#2A1F3D",
    bgLight: "#D9B98B",
    surface: "#1C152B",
    accentPrimary: "#F2A65A",
    accentSecondary: "#4B86A3",
    accentDanger: "#E85566",
    accentCaption: "#FF5C6C",
    textPrimary: "#FAF5EC",
    textMuted: "#B9A9C2",
    inkStroke: "#191326",
    gridColor: "rgba(242, 166, 90, 0.14)",
    archiveBg: "#E4D7BE",
    archiveInk: "#231B14",
    archiveAccent: "#D94336",
  },
};

export function getTheme(id: string): ThemePalette {
  return THEMES[(id as ThemeId) in THEMES ? (id as ThemeId) : "dark-science"];
}
