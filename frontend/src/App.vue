<template>
  <div class="app-container">
    <header class="header">
      <h1>多Agent任务调度仿真平台</h1>
      <div class="controls">
        <div class="time-display">
          <span>时间片: {{ timeSlice }}</span>
          <span v-if="isCompleted" class="status completed">已完成</span>
          <span v-else-if="isRunning" class="status running">运行中</span>
          <span v-else class="status idle">空闲</span>
        </div>
        <button 
          class="btn btn-primary" 
          @click="startSimulation"
          :disabled="isRunning && !isCompleted"
        >
          开始仿真
        </button>
        <button 
          class="btn btn-secondary" 
          @click="resetSimulation"
        >
          重置
        </button>
      </div>
    </header>
    
    <main class="main-content">
      <div class="graph-section">
        <div class="section-header">
          <h2>任务依赖图</h2>
          <div class="legend">
            <div class="legend-item">
              <span class="legend-color pending"></span>
              <span>待执行</span>
            </div>
            <div class="legend-item">
              <span class="legend-color ready"></span>
              <span>就绪</span>
            </div>
            <div class="legend-item">
              <span class="legend-color running"></span>
              <span>执行中</span>
            </div>
            <div class="legend-item">
              <span class="legend-color completed"></span>
              <span>已完成</span>
            </div>
          </div>
        </div>
        <TaskGraph :tasks="tasks" />
      </div>
      
      <div class="agent-section">
        <div class="section-header">
          <h2>Agent状态</h2>
        </div>
        <AgentPanel :agents="agents" :tasks="tasks" />
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import TaskGraph from './components/TaskGraph.vue'
import AgentPanel from './components/AgentPanel.vue'

const BACKEND_URL = 'http://localhost:8000'
const WS_URL = 'ws://localhost:8000/ws'

const tasks = ref([])
const agents = ref([])
const timeSlice = ref(0)
const isRunning = ref(false)
const isCompleted = ref(false)

let ws = null
let reconnectAttempts = 0
const maxReconnectAttempts = 10

const updateState = (data) => {
  tasks.value = data.tasks || []
  agents.value = data.agents || []
  timeSlice.value = data.time_slice || 0
  isRunning.value = data.is_running || false
  isCompleted.value = data.simulation_completed || false
}

const connectWebSocket = () => {
  if (reconnectAttempts >= maxReconnectAttempts) {
    console.log('Max reconnect attempts reached')
    return
  }
  
  ws = new WebSocket(WS_URL)
  
  ws.onopen = () => {
    console.log('WebSocket connected')
    reconnectAttempts = 0
  }
  
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      updateState(data)
    } catch (e) {
      console.error('Parse error:', e)
    }
  }
  
  ws.onclose = () => {
    console.log('WebSocket closed, reconnecting...')
    reconnectAttempts++
    setTimeout(connectWebSocket, 2000)
  }
  
  ws.onerror = (error) => {
    console.error('WebSocket error:', error)
  }
}

const fetchInitialState = async () => {
  try {
    const response = await fetch(`${BACKEND_URL}/api/state`)
    const data = await response.json()
    updateState(data)
  } catch (error) {
    console.error('Failed to fetch state:', error)
  }
}

const startSimulation = async () => {
  try {
    const response = await fetch(`${BACKEND_URL}/api/start`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })
    await response.json()
  } catch (error) {
    console.error('Failed to start simulation:', error)
  }
}

const resetSimulation = async () => {
  try {
    const response = await fetch(`${BACKEND_URL}/api/reset`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })
    await response.json()
    isCompleted.value = false
  } catch (error) {
    console.error('Failed to reset simulation:', error)
  }
}

onMounted(() => {
  fetchInitialState()
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>
