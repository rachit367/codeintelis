import React, { useMemo, useState, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Text, Stars, Line } from '@react-three/drei';
import * as THREE from 'three';

const COLORS = [
  '#00d4ff', '#ff0055', '#00ffcc', '#ffcc00', '#cc00ff',
  '#ff6600', '#33ff33', '#ff00ff', '#0066ff'
];

function Node({ position, name, color, size = 0.2, isSelected, isDimmed, onClick, onHover }) {
  const meshRef = useRef();
  const [hovered, setHovered] = useState(false);

  useFrame(() => {
    if (meshRef.current) {
      meshRef.current.rotation.y += 0.01;
      const targetScale = isSelected ? 1.5 : (hovered ? 1.2 : 1);
      meshRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.1);
    }
  });

  const opacity = isSelected ? 1 : (isDimmed ? 0.2 : 1);
  const emissiveIntensity = isSelected ? 3 : (hovered ? 2 : (isDimmed ? 0.1 : 0.5));

  return (
    <group position={position}>
      <mesh
        ref={meshRef}
        onClick={(e) => {
          e.stopPropagation();
          onClick();
        }}
        onPointerOver={() => {
          setHovered(true);
          onHover?.(true);
        }}
        onPointerOut={() => {
          setHovered(false);
          onHover?.(false);
        }}
      >
        <sphereGeometry args={[size, 32, 32]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={emissiveIntensity}
          transparent={isDimmed}
          opacity={opacity}
          toneMapped={false}
        />
      </mesh>
      {(hovered || isSelected) && (
        <Text
          position={[0, size + 0.3, 0]}
          fontSize={0.25}
          color="white"
          anchorX="center"
          anchorY="middle"
          outlineWidth={0.02}
          outlineColor="#000"
        >
          {name}
        </Text>
      )}
    </group>
  );
}

function ConnectionLine({ start, end, isHighlighted, isDimmed, color }) {
  return (
    <Line
      points={[start, end]}
      color={color}
      lineWidth={isHighlighted ? 2 : 1}
      transparent
      opacity={isHighlighted ? 0.8 : (isDimmed ? 0.05 : 0.3)}
    />
  );
}

function Galaxy({ dependencies, fileAnalyses }) {
  const [selectedDep, setSelectedDep] = useState(null);

  const { depNodes, fileNodes, links } = useMemo(() => {
    const nodes = [];
    const files = [];
    const connections = [];


    dependencies.forEach((dep, i) => {
      const phi = Math.acos(-1 + (2 * i) / dependencies.length);
      const theta = Math.sqrt(dependencies.length * Math.PI) * phi;
      const x = 5 * Math.cos(theta) * Math.sin(phi);
      const y = 5 * Math.sin(theta) * Math.sin(phi);
      const z = 5 * Math.cos(phi);
      nodes.push({
        id: dep.name,
        name: dep.name,
        position: [new THREE.Vector3(x, y, z)],
        color: COLORS[i % COLORS.length]
      });
    });


    const filePaths = Array.from(new Set(fileAnalyses.map(f => f.file_path)));
    filePaths.forEach((path, i) => {
      const phi = Math.acos(-1 + (2 * i) / filePaths.length);
      const theta = Math.sqrt(filePaths.length * Math.PI) * phi;
      const x = 12 * Math.cos(theta) * Math.sin(phi);
      const y = 12 * Math.sin(theta) * Math.sin(phi);
      const z = 12 * Math.cos(phi);

      const fa = fileAnalyses.find(f => f.file_path === path);
      const usedDeps = fa?.dependencies?.external || [];

      files.push({
        id: path,
        name: path.split('/').pop(),
        position: [x, y, z],
        deps: usedDeps
      });

      usedDeps.forEach(depName => {
        const depNode = nodes.find(n => n.id === depName);
        if (depNode) {
          connections.push({
            from: depNode.position[0],
            to: [x, y, z],
            depId: depName,
            color: depNode.color
          });
        }
      });
    });

    return { depNodes: nodes, fileNodes: files, links: connections };
  }, [dependencies, fileAnalyses]);

  return (
    <>
      <ambientLight intensity={0.5} />
      <pointLight position={[10, 10, 10]} intensity={1} />
      <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />

      {depNodes.map(node => (
        <Node
          key={node.id}
          {...node}
          position={node.position[0]}
          isSelected={selectedDep === node.id}
          isDimmed={selectedDep && selectedDep !== node.id}
          onClick={() => setSelectedDep(selectedDep === node.id ? null : node.id)}
          size={0.4}
        />
      ))}

      {fileNodes.map(node => {
        const isConnected = selectedDep && node.deps.includes(selectedDep);
        return (
          <Node
            key={node.id}
            {...node}
            color="#ffffff"
            size={0.1}
            isSelected={isConnected}
            isDimmed={selectedDep && !isConnected}
            onClick={() => {}}
          />
        );
      })}

      {links.map((link, i) => {
        const isHighlighted = selectedDep === link.depId;
        return (
          <ConnectionLine
            key={i}
            start={link.from}
            end={link.to}
            isHighlighted={isHighlighted}
            isDimmed={selectedDep && !isHighlighted}
            color={link.color}
          />
        );
      })}

      <OrbitControls autoRotate={!selectedDep} autoRotateSpeed={0.5} enablePan={false} />
    </>
  );
}

export default function DependencyGalaxyViewer({ dependencies = [], fileAnalyses = [], onClose }) {
  return (
    <div className="galaxy-viewer-container" style={{
      position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
      background: '#050505', zIndex: 1000, color: 'white'
    }}>
      <div style={{ position: 'absolute', top: 20, left: 20, zIndex: 1001, pointerEvents: 'none' }}>
        <h2 style={{ margin: 0, color: 'var(--accent-cyan)' }}>Dependency Galaxy</h2>
        <p style={{ margin: '5px 0', opacity: 0.7 }}>Visualizing connections between files and packages</p>
      </div>

      <button
        onClick={onClose}
        style={{
          position: 'absolute', top: 20, right: 20, zIndex: 1001,
          background: 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.2)',
          color: 'white', padding: '8px 16px', borderRadius: 20, cursor: 'pointer',
          backdropFilter: 'blur(10px)'
        }}
      >
        Close Viewer
      </button>

      <Canvas camera={{ position: [0, 0, 25], fov: 60 }}>
        <Galaxy dependencies={dependencies} fileAnalyses={fileAnalyses} />
      </Canvas>
    </div>
  );
}
