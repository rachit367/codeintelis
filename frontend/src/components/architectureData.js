







export const LAYER_COLORS = {
  user:        { bg: 'rgba(57,106,255,0.07)',  border: 'rgba(57,106,255,0.28)',   label: '#396aff' },
  entry:       { bg: 'rgba(139,92,246,0.07)',  border: 'rgba(139,92,246,0.28)',   label: '#8b5cf6' },
  application: { bg: 'rgba(22,211,238,0.07)', border: 'rgba(22,211,238,0.28)',   label: '#22d3ee' },
  data:        { bg: 'rgba(22,219,170,0.07)',  border: 'rgba(22,219,170,0.28)',   label: '#16dbaa' },
  ai:          { bg: 'rgba(252,104,179,0.07)', border: 'rgba(252,104,179,0.28)',  label: '#fc68b3' },
  integration: { bg: 'rgba(255,187,56,0.07)',  border: 'rgba(255,187,56,0.28)',   label: '#ffbb38' },
  security:    { bg: 'rgba(254,92,115,0.07)',  border: 'rgba(254,92,115,0.28)',   label: '#fe5c73' },
};

export const CATEGORIES = [
  { id: 'all',         label: 'All Services',  icon: '🌐' },
  { id: 'user',        label: 'User',          icon: '👤' },
  { id: 'entry',       label: 'Gateway',       icon: '🚪' },
  { id: 'compute',     label: 'Compute',       icon: '☸️'  },
  { id: 'data',        label: 'Data',          icon: '🗄️'  },
  { id: 'ai',          label: 'AI Services',   icon: '🧠' },
  { id: 'integration', label: 'Integration',   icon: '📨' },
  { id: 'security',    label: 'Security',      icon: '🛡️'  },
];





function extractServices(reportData) {
  if (!reportData) return [];
  return (
    reportData.service_decomposition ||
    reportData.report_data?.services ||
    reportData.report_data?.backend_plan?.services ||
    reportData.report_data?.modules ||
    reportData.modules ||
    reportData.services ||
    []
  );
}

function extractInfra(reportData) {
  if (!reportData) return {};
  return reportData.report_data?.infrastructure ||
         reportData.infrastructure ||
         {};
}

function serviceIcon(svc) {
  const n = (svc.service_name || svc.module_name || '').toLowerCase();
  const r = (svc.responsibility || '').toLowerCase();
  if (/auth|identity|login|user/.test(n + r))    return '🔑';
  if (/project|upload|ingest|file/.test(n + r))  return '📁';
  if (/analys/.test(n + r))                       return '🔬';
  if (/migrat/.test(n + r))                       return '🚀';
  if (/report|pdf/.test(n + r))                   return '📄';
  if (/frontend|ui|web|portal/.test(n + r))       return '🌐';
  if (/notification|email|alert/.test(n + r))     return '🔔';
  if (/payment|billing/.test(n + r))              return '💳';
  if (/search|index/.test(n + r))                 return '🔍';
  if (/api|gateway/.test(n + r))                  return '🚪';
  return '⚙️';
}

function svcTechStack(svc) {
  if (!svc.tech_stack) return [svc.technology || 'Microservice'];
  const ts = svc.tech_stack;
  return [ts.language, ts.framework, ts.database, ts.build_tool].filter(Boolean);
}

function svcId(svc, prefix = 'svc') {
  const name = svc.service_name || svc.module_name || 'unknown';
  return `${prefix}-${name.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '')}`;
}





const COL_H   = 560;
const COL_GAP = 50;
const NODE_W  = 130;
const COL_W   = 190;




export function buildDynamicArchitecture(reportData) {
  const nodes = [];
  const edges = [];
  let curX = 0;
  let edgeCounter = 0;

  const services = extractServices(reportData);
  const infra    = extractInfra(reportData);

  function addColumn(id, label, layer, width = COL_W) {
    nodes.push({
      id,
      type: 'layerGroup',
      data: { label, layer, width, height: COL_H },
      position: { x: curX, y: 0 },
      style: { pointerEvents: 'none', zIndex: -1 },
    });
    const x = curX;
    curX += width + COL_GAP;
    return x;
  }

  function addNode(id, parentNode, relX, relY, data) {
    nodes.push({
      id,
      type: 'serviceNode',
      extent: 'parent',
      parentNode,
      position: { x: relX, y: relY },
      data: { status: 'active', ...data },
    });
  }

  function addEdge(id, source, target, opts = {}) {
    edges.push({
      id: `${id}-${edgeCounter++}`,
      source,
      target,
      type: 'default',
      sourceHandle: opts.sourceHandle || 'right',
      targetHandle: opts.targetHandle || 'left',
      animated: opts.animated ?? false,
      style: {
        stroke: opts.color ?? '#396aff',
        strokeWidth: opts.width ?? 1.5,
        ...(opts.dashed ? { strokeDasharray: '6,4' } : {}),
      },
      ...opts.extra,
    });
  }

  const CX = (COL_W - NODE_W) / 2;


  const Y_STAGGER = 24;


  addColumn('col-user', '👤  User & Client', 'user');
  addNode('client-browser', 'col-user', CX, 80, {
    label: 'Client Browser',
    icon: '🌐',
    layer: 'user',
    category: 'user',
    description: 'End-user browser accessing the migrated application. Communicates exclusively via HTTPS to the API Gateway.',
    techStack: ['HTTPS', 'REST', 'Browser'],
  });
  addNode('client-devops', 'col-user', CX, 280, {
    label: 'CI / DevOps',
    icon: '🖥️',
    layer: 'user',
    category: 'user',
    description: 'CI/CD pipeline that builds Docker images and pushes to the container registry, then deploys to the cloud orchestrator.',
    techStack: ['Docker', 'CI/CD'],
  });


  addColumn('col-entry', '🚪  Edge & Gateway', 'entry');

  const apimLabel = infra.api_gateway || 'API Gateway';
  addNode('gw-apim', 'col-entry', CX, 80 + Y_STAGGER, {
    label: apimLabel,
    icon: '🚪',
    layer: 'entry',
    category: 'entry',
    description: 'Centralized ingress and traffic management.',
    techStack: [infra.api_gateway || 'API Management', 'HTTPS'],
  });

  const orchLabel = infra.orchestration || 'Container Orchestrator';
  addNode('gw-orchestrator', 'col-entry', CX, 280 + Y_STAGGER, {
    label: orchLabel,
    icon: '☸️',
    layer: 'entry',
    category: 'entry',
    description: 'Manages container scheduling, scaling, and health of all microservice pods.',
    techStack: [infra.orchestration || 'Kubernetes', 'Container'],
  });


  const visibleServices = services.slice(0, 8);
  const svcCols = Math.min(Math.max(visibleServices.length, 1), 4);
  const appColW = svcCols * (NODE_W + 30) + 10;
  addColumn('col-app', '⚙️  Microservices', 'application', appColW);

  const svcIds = [];
  visibleServices.forEach((svc, i) => {
    const id = svcId(svc);
    svcIds.push(id);
    const col = i % svcCols;
    const row = Math.floor(i / svcCols);


    const relX = 20 + col * (NODE_W + 30);

    const relY = 70 + row * 200 + col * 18;

    addNode(id, 'col-app', relX, relY, {
      label: svc.service_name || svc.module_name,
      icon: serviceIcon(svc),
      layer: 'application',
      category: 'compute',
      description: svc.responsibility,
      techStack: svcTechStack(svc),
    });



    addEdge(`e-gw-${id}`, 'gw-apim', id, { color: '#22d3ee', animated: true, sourceHandle: 'right', targetHandle: 'left' });
  });


  const hasAsync = infra.message_broker || services.some(s => s.communication?.async?.length > 0);
  const brokerLabel = infra.message_broker || 'Message Broker';
  if (hasAsync || services.length > 0) {
    addColumn('col-integration', '📨  Async Integration', 'integration');
    addNode('integration-bus', 'col-integration', CX, 180, {
      label: brokerLabel,
      icon: '📨',
      layer: 'integration',
      category: 'integration',
      description: 'Asynchronous message bus decoupling compute-heavy operations.',
      techStack: [infra.message_broker || 'Message Queue', 'AMQP'],
    });

    services.forEach(svc => {
      const id = svcId(svc);
      if (svc.communication?.async?.length > 0 || svc.apis?.length > 0) {
        addEdge(`e-${id}-bus`, id, 'integration-bus', { color: '#ffbb38', dashed: true, animated: true });
        addEdge(`e-bus-${id}`, 'integration-bus', id, { color: '#ffbb38', dashed: true, animated: true });
      }
    });
  }


  addColumn('col-data', '🗄️  Data & Storage', 'data');

  const dbTypes = new Set();
  services.forEach(svc => {
    if (svc.database?.type && svc.database.type !== 'None') {
      dbTypes.add(svc.database.type);
    }
  });
  if (dbTypes.size === 0) dbTypes.add('Relational Database');

  const dbTypeArr = [...dbTypes].slice(0, 3);
  dbTypeArr.forEach((dbType, i) => {
    const dbNodeId = `db-${dbType.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '')}`;


    addNode(dbNodeId, 'col-data', CX, 60 + i * 150, {
      label: dbType,
      icon: '🗄️',
      layer: 'data',
      category: 'data',
      description: 'Persistent data store.',
      techStack: [dbType],
    });


    services.forEach(svc => {
      if (svc.database?.type === dbType) {
        addEdge(`e-${svcId(svc)}-${dbNodeId}`, svcId(svc), dbNodeId, { color: '#16dbaa' });
      }
    });


    if (dbTypes.size === 1 && dbTypeArr.length === 1) {
      svcIds.forEach(id => {
        if (!edges.find(e => e.target === dbNodeId && e.source === id)) {
           addEdge(`e-${id}-db-gen`, id, dbNodeId, { color: '#16dbaa' });
        }
      });
    }
  });

  const blobLabel = infra.blob_storage || infra.storage || 'Object Storage';
  addNode('storage-blob', 'col-data', CX, 60 + dbTypeArr.length * 150, {
    label: blobLabel,
    icon: '💾',
    layer: 'data',
    category: 'data',
    techStack: [blobLabel, 'Binary'],
  });


  addColumn('col-security', '🛡️  Security & Ops', 'security');

  const keyVaultLabel = infra.secrets || 'Secrets Manager';
  addNode('sec-keyvault', 'col-security', CX, 60, {
    label: keyVaultLabel, icon: '🗝️', layer: 'security', category: 'security',
  });

  const registryLabel = infra.container_registry || 'Container Registry';
  addNode('sec-registry', 'col-security', CX, 220, {
    label: registryLabel, icon: '📦', layer: 'security', category: 'security',
  });

  addNode('sec-monitor', 'col-security', CX, 380, {
    label: 'Monitoring & Logs', icon: '📊', layer: 'security', category: 'security',
  });


  addEdge('e-browser-gw', 'client-browser', 'gw-apim', { color: '#396aff', animated: true, width: 2 });


  addEdge('e-devops-orch', 'client-devops', 'gw-orchestrator', { color: '#396aff', dashed: true });


  addEdge('e-gw-orch', 'gw-apim', 'gw-orchestrator', { color: '#8b5cf6', animated: true, width: 2, sourceHandle: 'bottom', targetHandle: 'top' });


  addEdge('e-orch-registry', 'gw-orchestrator', 'sec-registry', { color: '#fe5c73' });
  addEdge('e-orch-keyvault', 'gw-orchestrator', 'sec-keyvault', { color: '#fe5c73' });
  addEdge('e-orch-monitor', 'gw-orchestrator', 'sec-monitor', { color: '#fe5c73', dashed: true });


  svcIds.slice(0, 3).forEach(id => {
    addEdge(`e-${id}-blob`, id, 'storage-blob', { color: '#16dbaa' });
  });


  services.forEach(svc => {
    const fromId = svcId(svc);
    (svc.dependencies || []).forEach(dep => {
      const toId = `svc-${dep.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '')}`;
      if (svcIds.includes(toId) && fromId !== toId) {
        addEdge(`e-dep-${fromId}-${toId}`, fromId, toId, {
          color: '#8b5cf6', dashed: true, sourceHandle: 'bottom', targetHandle: 'top'
        });
      }
    });
  });

  return { nodes, edges };
}
