import { useEffect, useRef } from 'react';
import { NeatGradient, type NeatConfig } from '@firecms/neat';
import useTheme from '../hooks/Theme';

const gradientConfig: NeatConfig = {
    colors: [
        { color: '#554226', enabled: true },
        { color: '#03162D', enabled: true },
        { color: '#002027', enabled: true },
        { color: '#020210', enabled: true },
        { color: '#02152A', enabled: true },
        { color: '#B8D4E6', enabled: false },
    ],
    speed: 2,
    horizontalPressure: 3,
    verticalPressure: 5,
    waveFrequencyX: 1,
    waveFrequencyY: 3,
    waveAmplitude: 8,
    secondaryWaveEnabled: false,
    secondaryWaveFrequencyX: 3,
    secondaryWaveFrequencyY: 3,
    secondaryWaveAmplitude: 5,
    secondaryWaveSpeed: 0.6,
    secondaryWaveAngle: 1,
    shadows: 0,
    highlights: 2,
    colorBrightness: 1,
    colorSaturation: 6,
    wireframe: false,
    antialias: false,
    colorBlending: 7,
    backgroundColor: '#003FFF',
    backgroundAlpha: 1,
    grainScale: 2,
    grainSparsity: 0,
    grainIntensity: 0.175,
    grainSpeed: 1,
    resolution: 1,
    yOffset: 0,
    yOffsetWaveMultiplier: 1.8,
    yOffsetColorMultiplier: 2,
    yOffsetFlowMultiplier: 2.2,
    flowDistortionA: 3.1,
    flowDistortionB: 2.4,
    flowScale: 1.5,
    flowEase: 0.31,
    flowEnabled: false,
    enableProceduralTexture: false,
    transparentTextureVoid: false,
    textureMode: 'bitmap',
    bakeEdgeSoftness: 1,
    textureVoidLikelihood: 0.06,
    textureVoidWidthMin: 10,
    textureVoidWidthMax: 500,
    textureBandDensity: 0.8,
    textureColorBlending: 0.06,
    textureSeed: 333,
    textureEase: 0.8,
    proceduralBackgroundColor: '#FFED00',
    textureShapeTriangles: 20,
    textureShapeCircles: 15,
    textureShapeBars: 15,
    textureShapeSquiggles: 10,
    domainWarpEnabled: false,
    domainWarpIntensity: 0,
    domainWarpScale: 3,
    vignetteIntensity: 0,
    vignetteRadius: 0.8,
    fresnelEnabled: false,
    fresnelPower: 2,
    fresnelIntensity: 0.5,
    fresnelColor: '#FFFFFF',
    iridescenceEnabled: false,
    iridescenceIntensity: 0.5,
    iridescenceSpeed: 1,
    prismEdgeEnabled: false,
    prismEdgeIntensity: 0.5,
    prismEdgeThinness: 3,
    prismEdgeSpread: 1,
    prismEdgeSpeed: 0.5,
    prismEdgeRipple: 1,
    bloomIntensity: 0,
    bloomThreshold: 0.7,
    chromaticAberration: 0,
    shapeType: 'plane',
    shapeRotationX: 0,
    shapeRotationY: 0,
    shapeRotationZ: 0,
    shapeAutoRotateSpeedX: 0,
    shapeAutoRotateSpeedY: 0,
    sphereRadius: 15,
    torusRadius: 15,
    torusTube: 5,
    cylinderRadius: 10,
    cylinderHeight: 40,
    planeBend: 0,
    planeTwist: 0,
    silhouetteFade: 0.25,
    cylinderFade: 0.08,
    ribbonFade: 0.05,
    flatShading: true,
    cameraLock: true,
    cameraX: 0,
    cameraY: 0,
    cameraZ: 0,
    cameraRotationX: 0,
    cameraRotationY: 0,
    cameraRotationZ: 0,
    cameraZoom: 1,
};

export default function GradientBackground() {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const { theme } = useTheme();

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const themeConfig: NeatConfig =
            theme === 'dark'
                ? {
                      ...gradientConfig,
                      colors: [
                          { color: '#1D356D', enabled: true },
                          { color: '#52366F', enabled: true },
                          { color: '#86396E', enabled: true },
                          { color: '#C23E73', enabled: true },
                      ],
                      backgroundColor: '#11131F',
                      highlights: 4,
                      colorBrightness: 1.2,
                      colorSaturation: 6,
                      colorBlending: 6,
                  }
                : gradientConfig;
        const gradient = new NeatGradient({ ref: canvas, ...themeConfig });
        const syncScroll = () => {
            gradient.yOffset = window.scrollY;
        };

        window.addEventListener('scroll', syncScroll, { passive: true });
        syncScroll();

        return () => {
            window.removeEventListener('scroll', syncScroll);
            gradient.destroy();
        };
    }, [theme]);

    return (
        <canvas
            ref={canvasRef}
            className="pointer-events-none absolute inset-0 z-0 h-full w-full"
            aria-hidden="true"
        />
    );
}
