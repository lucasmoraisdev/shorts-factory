import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import {
  AnimatedRiver,
  CartoonCar,
  CartoonPuff,
  CartoonWorker,
  EarthStrata,
  INK,
  RetroSkyAndClouds,
} from "./CartoonActors";

interface SceneProps {
  durationFrames: number;
}

/** Scene 1: Suspension bridge + moving cars + X-ray underwater pier reveal */
export const BridgeParadoxScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const car1X = ((frame * 7.5) % 1300) - 110;
  const car2X = ((frame * 5.2 + 520) % 1300) - 110;
  const xrayProgress = spring({ frame: Math.max(0, frame - 24), fps, config: { damping: 14, stiffness: 80 } });
  const qBounce = Math.sin(frame * 0.22) * 14;

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <RetroSkyAndClouds frame={frame} />
      <EarthStrata y={1180} />
      <AnimatedRiver frame={frame} y={840} height={360} />

      {/* Suspension Bridge Towers (Woody-Woodpecker retro terracotta red) */}
      {[290, 790].map((tx, idx) => (
        <g key={idx}>
          {/* Submerged concrete pier descending into bedrock */}
          <rect
            x={tx - 58}
            y={740}
            width={116}
            height={780}
            rx={12}
            fill="#CBD5E1"
            stroke={INK}
            strokeWidth={6}
            opacity={0.35 + 0.65 * xrayProgress}
          />
          {/* Deep anchor piles */}
          {[-34, 0, 34].map((ox) => (
            <rect
              key={ox}
              x={tx + ox - 10}
              y={1460}
              width={20}
              height={160}
              fill="#94A3B8"
              stroke={INK}
              strokeWidth={4}
              opacity={xrayProgress}
            />
          ))}
          {/* Red bridge tower above water */}
          <rect x={tx - 32} y={400} width={64} height={350} rx={8} fill="#E11D48" stroke={INK} strokeWidth={6} />
          <rect x={tx - 46} y={470} width={92} height={24} rx={6} fill="#FB7185" stroke={INK} strokeWidth={5} />
          <rect x={tx - 46} y={560} width={92} height={24} rx={6} fill="#FB7185" stroke={INK} strokeWidth={5} />
        </g>
      ))}

      {/* Suspension cables */}
      <path
        d="M 0 650 Q 145 640 290 420 Q 540 710 790 420 Q 935 640 1080 650"
        fill="none"
        stroke="#9F1239"
        strokeWidth={10}
      />
      {Array.from({ length: 14 }).map((_, i) => {
        const x = 60 + i * 74;
        return <line key={i} x1={x} y1={560} x2={x} y2={670} stroke={INK} strokeWidth={3} opacity={0.6} />;
      })}

      {/* Road Deck */}
      <rect x={0} y={665} width={1080} height={34} fill="#334155" stroke={INK} strokeWidth={6} />
      <line x1={0} y1={682} x2={1080} y2={682} stroke="#FACC15" strokeWidth={5} strokeDasharray="32 24" />

      {/* Moving retro cartoon cars! */}
      <CartoonCar x={car1X} y={664} color="#FACC15" frame={frame} scale={0.9} />
      <CartoonCar x={car2X} y={664} color="#22C55E" frame={frame + 12} scale={0.85} />

      {/* Animated underwater callout circle + "?" */}
      <g transform={`translate(540, ${1080 + qBounce})`} opacity={xrayProgress}>
        <circle r={74} fill="#FEF08A" stroke={INK} strokeWidth={6} />
        <text
          x={0}
          y={28}
          textAnchor="middle"
          fill="#DC2626"
          fontSize="94"
          fontWeight="900"
          stroke={INK}
          strokeWidth="3"
        >
          ?
        </text>
      </g>
    </svg>
  );
};

/** Scene 2: Bobbing yellow barge crane driving 6 steel sheet piles into riverbed one by one! */
export const CofferdamBargeScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const numPiles = 6;
  const framesPerPile = Math.max(18, Math.floor((durationFrames - 10) / numPiles));
  const activePile = Math.min(numPiles - 1, Math.floor(frame / framesPerPile));
  const localF = frame % framesPerPile;

  const bargeBob = Math.sin(frame * 0.14) * 10;
  const bargeTilt = Math.sin(frame * 0.1) * 2.2;
  const pileStartX = 430;
  const pileSpacing = 76;
  const targetX = pileStartX + activePile * pileSpacing;

  // Hammer slams twice per pile!
  const hammerCycle = (localF % 10) / 10;
  const hammerDrop = hammerCycle < 0.5 ? interpolate(hammerCycle, [0, 0.5], [-110, 0]) : interpolate(hammerCycle, [0.5, 1], [0, -110]);
  const shakeY = hammerCycle >= 0.45 && hammerCycle <= 0.62 ? 8 : 0;

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <g transform={`translate(0, ${shakeY})`}>
        <RetroSkyAndClouds frame={frame} />
        <EarthStrata y={1200} />
        <AnimatedRiver frame={frame} y={840} height={380} />

        {/* 6 Steel Sheet Piles being driven down sequentially */}
        {Array.from({ length: numPiles }).map((_, i) => {
          const px = pileStartX + i * pileSpacing;
          let py = 540;
          if (i < activePile) {
            py = 760; // fully hammered into clay!
          } else if (i === activePile) {
            py = interpolate(localF, [0, framesPerPile], [560, 760], { extrapolateRight: "clamp" });
          } else {
            return null; // not placed yet
          }
          return (
            <g key={i}>
              <rect
                x={px - 28}
                y={py}
                width={56}
                height={590}
                rx={4}
                fill={i % 2 === 0 ? "#64748B" : "#94A3B8"}
                stroke={INK}
                strokeWidth={5}
              />
              {/* Corrugation highlight */}
              <line x1={px - 8} y1={py + 12} x2={px - 8} y2={py + 570} stroke="#CBD5E1" strokeWidth={6} />
            </g>
          );
        })}

        {/* Floating Yellow Crane Barge */}
        <g transform={`translate(215, ${845 + bargeBob}) rotate(${bargeTilt})`}>
          {/* Barge hull */}
          <path d="M -175 -10 L 175 -10 L 145 68 L -145 68 Z" fill="#F59E0B" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
          <rect x={-165} y={-24} width={330} height={18} fill="#DC2626" stroke={INK} strokeWidth={5} />
          {/* Crane cabin */}
          <rect x={-70} y={-110} width={120} height={86} rx={12} fill="#FACC15" stroke={INK} strokeWidth={6} />
          <rect x={-10} y={-94} width={48} height={38} rx={6} fill="#BAE6FD" stroke={INK} strokeWidth={4} />
          {/* Crane boom arm reaching toward the active pile */}
          <line
            x1={20}
            y1={-90}
            x2={targetX - 215}
            y2={-360}
            stroke="#EA580C"
            strokeWidth={22}
            strokeLinecap="round"
          />
          <line
            x1={20}
            y1={-90}
            x2={targetX - 215}
            y2={-360}
            stroke={INK}
            strokeWidth={6}
            strokeLinecap="round"
          />
        </g>

        {/* Pile Driver Hammer smashing down */}
        <g transform={`translate(${targetX}, ${590 + hammerDrop})`}>
          <line x1={0} y1={-110} x2={0} y2={0} stroke={INK} strokeWidth={6} />
          <rect x={-44} y={0} width={88} height={95} rx={12} fill="#EF4444" stroke={INK} strokeWidth={6} />
          <rect x={-30} y={24} width={60} height={18} fill="#FACC15" stroke={INK} strokeWidth={4} />
        </g>

        {/* Impact dust puff + comic star */}
        <CartoonPuff x={targetX} y={705} progress={hammerCycle > 0.45 ? (hammerCycle - 0.45) * 2 : 0} />
      </g>
    </svg>
  );
};

/** Scene 3: Close-up interlocking steel walls blocking rushing blue water pressure! */
export const InterlockingSteelScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const waterPulse = Math.sin(frame * 0.25) * 18;
  const arrowSlide = (frame * 6) % 140;

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <RetroSkyAndClouds frame={frame} />
      <EarthStrata y={1280} />

      {/* LEFT SIDE: High-pressure rushing river water */}
      <rect x={0} y={760} width={540} height={540} fill="#0EA5E9" stroke={INK} strokeWidth={6} />
      {/* Animated pressure arrows slamming against the steel wall */}
      {[860, 980, 1100, 1210].map((ay, idx) => {
        const ax = 70 + ((arrowSlide + idx * 35) % 270);
        return (
          <g key={idx} transform={`translate(${ax}, ${ay})`}>
            <line x1={0} y1={0} x2={130} y2={0} stroke="#FEF08A" strokeWidth={12} strokeLinecap="round" />
            <polygon points="155,0 118,-22 118,22" fill="#FEF08A" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          </g>
        );
      })}

      {/* RIGHT SIDE: Bone-dry protected work zone */}
      <rect x={540} y={760} width={540} height={520} fill="#FEF9C3" fillOpacity={0.35} />
      {/* Animated splash crown bouncing off the left of wall */}
      <path
        d={`M 450 ${760 + waterPulse * 0.5} Q 485 ${690 - waterPulse} 510 755`}
        fill="#38BDF8"
        stroke={INK}
        strokeWidth={5}
      />

      {/* Center Interlocking Steel Sheet Wall snapping down */}
      {[0, 1, 2].map((seg) => {
        const drop = spring({
          frame: Math.max(0, frame - seg * 12),
          fps,
          config: { damping: 12, stiffness: 110 },
        });
        const yOff = interpolate(drop, [0, 1], [-420, 0]);
        return (
          <g key={seg} transform={`translate(0, ${yOff})`}>
            <rect
              x={495 + seg * 26}
              y={580}
              width={48}
              height={940}
              rx={8}
              fill={seg === 1 ? "#64748B" : "#94A3B8"}
              stroke={INK}
              strokeWidth={6}
            />
            {/* Interlock joint rivets */}
            {[720, 900, 1080, 1260].map((ry) => (
              <circle key={ry} cx={519 + seg * 26} cy={ry} r={8} fill="#FACC15" stroke={INK} strokeWidth={3} />
            ))}
          </g>
        );
      })}

      {/* Dry-side badge + waving worker */}
      <CartoonWorker x={780} y={1248} frame={frame} facing={-1} scale={1.55} />
    </svg>
  );
};

/** Scene 4: Water drains live inside cofferdam + red pumps spraying + yellow struts + walking engineers! */
export const DewateringPitScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Water drains from full (y=860) down to empty (y=1240)
  const drainRatio = interpolate(frame, [6, Math.max(40, durationFrames * 0.62)], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const waterTopY = interpolate(drainRatio, [0, 1], [1250, 860]);
  const pumpShake = Math.sin(frame * 1.3) * 3;
  const jetDash = -(frame * 14);

  // Two engineers walking back and forth inside once water lowers
  const workerVisible = drainRatio < 0.35 ? 1 : 0;
  const w1X = 350 + Math.sin(frame * 0.06) * 140;
  const w1Facing: 1 | -1 = Math.cos(frame * 0.06) >= 0 ? 1 : -1;
  const w2X = 680 + Math.cos(frame * 0.05) * 120;
  const w2Facing: 1 | -1 = -Math.sin(frame * 0.05) >= 0 ? 1 : -1;

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <RetroSkyAndClouds frame={frame} />
      <EarthStrata y={1250} />

      {/* River on BOTH outsides of the cofferdam */}
      <AnimatedRiver frame={frame} y={840} height={420} />

      {/* Dry pit interior cutout */}
      <rect x={210} y={740} width={660} height={515} fill="#FEF3C7" stroke={INK} strokeWidth={6} />

      {/* Draining water level inside pit! */}
      {drainRatio > 0.01 ? (
        <rect
          x={214}
          y={waterTopY}
          width={652}
          height={Math.max(0, 1254 - waterTopY)}
          fill="#38BDF8"
          stroke={INK}
          strokeWidth={5}
        />
      ) : null}

      {/* Left & Right Steel Cofferdam Walls */}
      <rect x={170} y={710} width={44} height={740} rx={6} fill="#64748B" stroke={INK} strokeWidth={6} />
      <rect x={866} y={710} width={44} height={740} rx={6} fill="#64748B" stroke={INK} strokeWidth={6} />

      {/* 3 Heavy Yellow Cross-Bracing Struts sliding in as water drops */}
      {[880, 1020, 1150].map((sy, idx) => {
        const sAnim = spring({
          frame: Math.max(0, frame - 18 - idx * 14),
          fps,
          config: { damping: 14, stiffness: 120 },
        });
        return (
          <g key={sy} opacity={sAnim} transform={`scale(${sAnim}, 1)`} style={{ transformOrigin: "540px 0px" }}>
            <rect x={214} y={sy} width={652} height={32} fill="#F59E0B" stroke={INK} strokeWidth={5} />
            <line x1={230} y1={sy + 16} x2={850} y2={sy + 16} stroke="#FEF08A" strokeWidth={5} strokeDasharray="24 18" />
          </g>
        );
      })}

      {/* 2 Vibrating Red Water Pumps shooting water arcs outside! */}
      {[
        { px: 280, dir: -1 },
        { px: 800, dir: 1 },
      ].map(({ px, dir }, idx) => (
        <g key={idx}>
          <g transform={`translate(${px}, ${1215 + pumpShake})`}>
            <rect x={-38} y={-40} width={76} height={54} rx={10} fill="#DC2626" stroke={INK} strokeWidth={5} />
            <circle cx={0} cy={-14} r={14} fill="#FACC15" stroke={INK} strokeWidth={4} />
          </g>
          {/* Pumping hose + splashing water stream */}
          <path
            d={`M ${px} 1175 L ${px} 700 Q ${px + dir * 75} 620 ${px + dir * 150} 790`}
            fill="none"
            stroke="#334155"
            strokeWidth={14}
            strokeLinecap="round"
          />
          {drainRatio > 0.02 ? (
            <path
              d={`M ${px + dir * 145} 780 Q ${px + dir * 185} 775 ${px + dir * 210} 865`}
              fill="none"
              stroke="#38BDF8"
              strokeWidth={18}
              strokeDasharray="22 14"
              strokeDashoffset={jetDash}
              strokeLinecap="round"
            />
          ) : null}
        </g>
      ))}

      {/* Walking cartoon engineers inspecting the dry floor! */}
      {workerVisible ? (
        <g>
          <CartoonWorker x={w1X} y={1216} frame={frame} facing={w1Facing} scale={1.15} />
          <CartoonWorker x={w2X} y={1216} frame={frame + 15} facing={w2Facing} scale={1.1} />
        </g>
      ) : null}
    </svg>
  );
};

/** Scene 5: Spinning drill boring bedrock + rebar cages lowering + concrete filling shafts! */
export const BedrockPilesScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();

  const drillY = interpolate(frame, [0, durationFrames * 0.45], [880, 1520], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const concreteFill = interpolate(frame, [durationFrames * 0.42, durationFrames * 0.9], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const augerSpin = (frame * 18) % 40;
  const shaftXs = [330, 540, 750];

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <RetroSkyAndClouds frame={frame} />
      <EarthStrata y={1020} />

      {/* Dry Cofferdam Floor */}
      <rect x={160} y={660} width={760} height={365} fill="#FEF3C7" stroke={INK} strokeWidth={6} />
      <rect x={120} y={640} width={44} height={680} fill="#64748B" stroke={INK} strokeWidth={6} />
      <rect x={916} y={640} width={44} height={680} fill="#64748B" stroke={INK} strokeWidth={6} />

      {/* 3 Deep Bedrock Foundation Shafts */}
      {shaftXs.map((sx, idx) => {
        const holeH = idx === 1 ? Math.max(80, drillY - 1020) : 540;
        const fillH = 540 * concreteFill;
        return (
          <g key={sx}>
            {/* Bored shaft hole */}
            <rect x={sx - 44} y={1020} width={88} height={holeH} rx={12} fill="#1E293B" stroke={INK} strokeWidth={6} />
            {/* Rising poured concrete */}
            {fillH > 4 ? (
              <rect
                x={sx - 40}
                y={1020 + 540 - fillH}
                width={80}
                height={fillH}
                rx={8}
                fill="#CBD5E1"
                stroke={INK}
                strokeWidth={4}
              />
            ) : null}
            {/* Orange steel rebar cage */}
            <g stroke="#F97316" strokeWidth={5}>
              <line x1={sx - 22} y1={1035} x2={sx - 22} y2={1540} />
              <line x1={sx + 22} y1={1035} x2={sx + 22} y2={1540} />
              {Array.from({ length: 8 }).map((_, r) => (
                <line key={r} x1={sx - 26} y1={1070 + r * 62} x2={sx + 26} y2={1070 + r * 62} />
              ))}
            </g>
          </g>
        );
      })}

      {/* Giant Yellow & Red Drill Rig on Center Shaft */}
      <g transform="translate(540, 0)">
        <rect x={-95} y={880} width={190} height={140} rx={16} fill="#F59E0B" stroke={INK} strokeWidth={6} />
        <rect x={-26} y={610} width={52} height={290} fill="#DC2626" stroke={INK} strokeWidth={6} />
        {/* Spinning drill shaft */}
        <line x1={0} y1={720} x2={0} y2={drillY} stroke="#E2E8F0" strokeWidth={24} />
        <line
          x1={0}
          y1={720}
          x2={0}
          y2={drillY}
          stroke={INK}
          strokeWidth={18}
          strokeDasharray="18 22"
          strokeDashoffset={-augerSpin}
        />
        {/* Drill bit tip */}
        <polygon
          points={`-32,${drillY - 20} 32,${drillY - 20} 0,${drillY + 34}`}
          fill="#FACC15"
          stroke={INK}
          strokeWidth={5}
        />
      </g>

      {/* Cartoon worker directing the drill */}
      <CartoonWorker x={235} y={988} frame={frame} facing={1} scale={1.15} />
    </svg>
  );
};

/** Scene 6: Cofferdam walls pulled out, river closes around solid pier, cars zoom across! */
export const FinalBridgeScene: React.FC<SceneProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();

  const wallLift = interpolate(frame, [0, Math.max(35, durationFrames * 0.42)], [0, -760], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const car1X = ((frame * 9.0) % 1320) - 120;
  const car2X = ((frame * 6.5 + 480) % 1320) - 120;
  const car3X = ((frame * 7.8 + 900) % 1320) - 120;
  const sparkleScale = 0.7 + 0.4 * Math.sin(frame * 0.35);

  return (
    <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
      <RetroSkyAndClouds frame={frame} />
      <EarthStrata y={1200} />

      {/* Finished Concrete Bridge Pier & Anchored Piles */}
      <rect x={445} y={690} width={190} height={630} rx={16} fill="#E2E8F0" stroke={INK} strokeWidth={6} />
      {[-56, 0, 56].map((ox) => (
        <rect key={ox} x={540 + ox - 18} y={1280} width={36} height={280} rx={8} fill="#94A3B8" stroke={INK} strokeWidth={5} />
      ))}

      {/* River flowing peacefully around the solid pier */}
      <AnimatedRiver frame={frame} y={845} height={380} />

      {/* Temporary steel cofferdam walls being pulled UP & OUT! */}
      <g transform={`translate(0, ${wallLift})`}>
        <rect x={365} y={710} width={36} height={580} rx={6} fill="#64748B" stroke={INK} strokeWidth={5} />
        <rect x={679} y={710} width={36} height={580} rx={6} fill="#64748B" stroke={INK} strokeWidth={5} />
        <line x1={383} y1={0} x2={383} y2={710} stroke={INK} strokeWidth={5} />
        <line x1={697} y1={0} x2={697} y2={710} stroke={INK} strokeWidth={5} />
      </g>

      {/* Finished Red Bridge Tower + Deck */}
      <rect x={485} y={360} width={110} height={340} rx={10} fill="#E11D48" stroke={INK} strokeWidth={6} />
      <rect x={465} y={445} width={150} height={28} rx={6} fill="#FB7185" stroke={INK} strokeWidth={5} />
      <path d="M 0 650 Q 260 640 540 380 Q 820 640 1080 650" fill="none" stroke="#9F1239" strokeWidth={11} />
      <rect x={0} y={665} width={1080} height={38} fill="#334155" stroke={INK} strokeWidth={6} />
      <line x1={0} y1={684} x2={1080} y2={684} stroke="#FACC15" strokeWidth={5} strokeDasharray="34 24" />

      {/* Happy retro cars zooming across the finished bridge */}
      <CartoonCar x={car1X} y={664} color="#FACC15" frame={frame} scale={0.92} />
      <CartoonCar x={car2X} y={664} color="#38BDF8" frame={frame + 10} scale={0.88} />
      <CartoonCar x={car3X} y={664} color="#22C55E" frame={frame + 22} scale={0.9} />

      {/* Cartoon mission-complete sparkles */}
      {[
        { x: 400, y: 410 },
        { x: 690, y: 460 },
      ].map((sp, i) => (
        <g key={i} transform={`translate(${sp.x}, ${sp.y}) scale(${sparkleScale})`}>
          <path
            d="M 0 -28 L 8 -8 L 28 0 L 8 8 L 0 28 L -8 8 L -28 0 L -8 -8 Z"
            fill="#FEF08A"
            stroke={INK}
            strokeWidth={4}
          />
        </g>
      ))}
    </svg>
  );
};
