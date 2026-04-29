<template>
  <div ref="networkContainer" class="network-container"></div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { Network, DataSet } from 'vis-network/standalone'
import 'vis-network/styles/vis-network.css'

const props = defineProps({
  tasks: {
    type: Array,
    default: () => []
  }
})

const networkContainer = ref(null)
let network = null
let nodes = null
let edges = null
let fitTimer = null

const taskStatusColors = {
  pending: {
    background: '#9ca3af',
    border: '#6b7280',
    highlight: { background: '#6b7280', border: '#4b5563' },
    hover: { background: '#9ca3af', border: '#6b7280' }
  },
  ready: {
    background: '#3b82f6',
    border: '#2563eb',
    highlight: { background: '#2563eb', border: '#1d4ed8' },
    hover: { background: '#3b82f6', border: '#2563eb' }
  },
  running: {
    background: '#f59e0b',
    border: '#d97706',
    highlight: { background: '#d97706', border: '#b45309' },
    hover: { background: '#f59e0b', border: '#d97706' }
  },
  completed: {
    background: '#10b981',
    border: '#059669',
    highlight: { background: '#059669', border: '#047857' },
    hover: { background: '#10b981', border: '#059669' }
  },
  blocked: {
    background: '#9ca3af',
    border: '#6b7280',
    highlight: { background: '#6b7280', border: '#4b5563' },
    hover: { background: '#9ca3af', border: '#6b7280' }
  }
}

const getTaskLevel = (task, tasks, visited = new Set()) => {
  if (visited.has(task.id)) return 0
  visited.add(task.id)
  
  if (!task.dependencies || task.dependencies.length === 0) {
    return 0
  }
  
  let maxDepLevel = -1
  for (const depId of task.dependencies) {
    const depTask = tasks.find(t => t.id === depId)
    if (depTask) {
      const depLevel = getTaskLevel(depTask, tasks, visited)
      maxDepLevel = Math.max(maxDepLevel, depLevel)
    }
  }
  
  return maxDepLevel + 1
}

const getNodeFromTask = (task, tasks) => {
  const status = task.status || 'pending'
  const colors = taskStatusColors[status] || taskStatusColors.pending
  
  const progressLabel = task.progress > 0 && task.progress < 1 
    ? `\n${Math.round(task.progress * 100)}%` 
    : ''
  
  const level = getTaskLevel(task, tasks)
  
  return {
    id: task.id,
    label: `${task.name}${progressLabel}`,
    group: status,
    level: level,
    color: colors,
    shape: 'box',
    borderWidth: 2,
    borderWidthSelected: 3,
    shadow: status === 'running',
    font: {
      size: 12,
      color: '#ffffff',
      align: 'center'
    },
    margin: {
      top: 8,
      right: 12,
      bottom: 8,
      left: 12
    }
  }
}

const getEdgeFromDependency = (fromId, toId) => {
  return {
    id: `${fromId}-${toId}`,
    from: fromId,
    to: toId,
    arrows: 'to',
    color: {
      color: '#94a3b8',
      highlight: '#64748b',
      hover: '#64748b'
    },
    width: 2,
    smooth: {
      type: 'cubicBezier',
      forceDirection: 'vertical',
      roundness: 0.5
    }
  }
}

const scheduleFit = () => {
  if (fitTimer) clearTimeout(fitTimer)
  fitTimer = setTimeout(() => {
    if (network && nodes && nodes.length > 0) {
      try {
        network.fit({
          animation: {
            duration: 300,
            easingFunction: 'easeInOutQuad'
          },
          margin: 50
        })
      } catch (e) {
        console.log('Fit error:', e)
      }
    }
  }, 100)
}

const updateNetworkData = () => {
  if (!nodes || !edges || !network) return
  
  if (props.tasks.length === 0) return
  
  const newNodes = props.tasks.map(task => getNodeFromTask(task, props.tasks))
  nodes.update(newNodes)
  
  const allEdges = []
  props.tasks.forEach(task => {
    (task.dependencies || []).forEach(depId => {
      if (props.tasks.some(t => t.id === depId)) {
        allEdges.push(getEdgeFromDependency(depId, task.id))
      }
    })
  })
  
  const currentEdgeIds = new Set(allEdges.map(e => e.id))
  const existingEdgeIds = new Set(edges.getIds())
  
  const edgesToRemove = [...existingEdgeIds].filter(id => !currentEdgeIds.has(id))
  if (edgesToRemove.length > 0) {
    edges.remove(edgesToRemove)
  }
  
  edges.update(allEdges)
  
  scheduleFit()
}

const initNetwork = () => {
  if (!networkContainer.value) return
  
  nodes = new DataSet([])
  edges = new DataSet([])
  
  const container = networkContainer.value
  
  const options = {
    autoResize: true,
    nodes: {
      shape: 'box',
      borderWidth: 2,
      borderWidthSelected: 3,
      shadow: {
        enabled: true,
        color: 'rgba(0,0,0,0.3)',
        size: 10,
        x: 3,
        y: 3
      },
      font: {
        size: 12,
        color: '#ffffff',
        align: 'center'
      },
      margin: {
        top: 8,
        right: 12,
        bottom: 8,
        left: 12
      },
      widthConstraint: {
        minimum: 80,
        maximum: 140
      }
    },
    edges: {
      arrows: {
        to: {
          enabled: true,
          scaleFactor: 0.5
        }
      },
      color: {
        color: '#94a3b8',
        highlight: '#64748b',
        hover: '#64748b'
      },
      width: 2,
      selectionWidth: 2,
      smooth: {
        type: 'cubicBezier',
        forceDirection: 'vertical',
        roundness: 0.5
      }
    },
    layout: {
      hierarchical: {
        enabled: true,
        levelSeparation: 120,
        nodeSpacing: 100,
        treeSpacing: 150,
        blockShifting: true,
        edgeMinimization: true,
        parentCentralization: true,
        direction: 'UD',
        sortMethod: 'directed'
      }
    },
    physics: {
      enabled: false
    },
    interaction: {
      dragNodes: false,
      dragView: true,
      hideEdgesOnDrag: false,
      hideNodesOnDrag: false,
      hover: true,
      hoverConnectedEdges: true,
      keyboard: {
        enabled: false
      },
      multiselect: false,
      navigationButtons: false,
      selectable: true,
      selectConnectedEdges: true,
      tooltipDelay: 300,
      zoomSpeed: 1.0,
      zoomView: true
    }
  }
  
  network = new Network(container, { nodes, edges }, options)
  
  setTimeout(() => {
    if (network && networkContainer.value) {
      network.redraw()
      scheduleFit()
    }
  }, 300)
}

watch(
  () => props.tasks,
  () => {
    nextTick(() => {
      updateNetworkData()
    })
  },
  { deep: true }
)

onMounted(() => {
  nextTick(() => {
    initNetwork()
    setTimeout(() => {
      updateNetworkData()
    }, 100)
  })
})

onUnmounted(() => {
  if (fitTimer) clearTimeout(fitTimer)
  if (network) {
    network.destroy()
    network = null
  }
})
</script>

<style scoped>
.network-container {
  width: 100%;
  height: 100%;
  min-height: 500px;
  border-radius: 8px;
  background: #f8fafc;
  overflow: hidden;
}
</style>
