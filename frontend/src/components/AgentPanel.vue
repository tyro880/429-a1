<template>
  <div class="agent-panel">
    <div 
      v-for="agent in sortedAgents" 
      :key="agent.id" 
      class="agent-card"
      :class="{
        'agent-idle': agent.status === 'idle',
        'agent-busy': agent.status === 'busy',
        'agent-fault': agent.status === 'fault'
      }"
    >
      <div class="agent-header">
        <div class="agent-name">{{ agent.name }}</div>
        <div class="agent-status-badge" :class="`status-${agent.status}`">
          {{ getStatusText(agent.status) }}
        </div>
      </div>
      
      <div class="agent-content">
        <div v-if="agent.status === 'busy' && currentTask" class="current-task">
          <div class="task-label">当前任务:</div>
          <div class="task-name">{{ currentTask.name }}</div>
        </div>
        
        <div v-else-if="agent.status === 'idle'" class="idle-message">
          等待分配任务...
        </div>
        
        <div v-else-if="agent.status === 'fault'" class="fault-message">
          Agent故障
        </div>
      </div>
      
      <div class="progress-section">
        <div v-if="agent.status === 'busy'" class="progress-container">
          <div class="progress-header">
            <span class="progress-label">进度</span>
            <span class="progress-value">{{ progressPercent }}%</span>
          </div>
          <div class="progress-bar">
            <div 
              class="progress-fill"
              :style="{ width: `${progressPercent}%` }"
            ></div>
          </div>
        </div>
        
        <div v-else class="progress-placeholder">
          <span v-if="agent.status === 'idle'" class="placeholder-idle">
            --
          </span>
          <span v-else-if="agent.status === 'fault'" class="placeholder-fault">
            --
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  agents: {
    type: Array,
    default: () => []
  },
  tasks: {
    type: Array,
    default: () => []
  }
})

const sortedAgents = computed(() => {
  return [...props.agents].sort((a, b) => a.id.localeCompare(b.id))
})

const getStatusText = (status) => {
  const statusMap = {
    idle: '空闲',
    busy: '执行中',
    fault: '故障'
  }
  return statusMap[status] || status
}

const getAgentTask = (agent) => {
  if (!agent.current_task_id) return null
  return props.tasks.find(t => t.id === agent.current_task_id) || null
}

const currentTask = computed(() => {
  return (agent) => getAgentTask(agent)
})

const progressPercent = computed(() => {
  return (agent) => {
    const task = getAgentTask(agent)
    if (!task) return 0
    return Math.round(task.progress * 100)
  }
})
</script>

<style scoped>
.agent-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 8px 0;
}

.agent-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  border: 2px solid #e2e8f0;
  transition: all 0.3s ease;
}

.agent-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
}

.agent-card.agent-idle {
  border-color: #94a3b8;
}

.agent-card.agent-busy {
  border-color: #f59e0b;
  animation: pulse-border 2s infinite;
}

.agent-card.agent-fault {
  border-color: #ef4444;
}

@keyframes pulse-border {
  0%, 100% {
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.2);
  }
  50% {
    box-shadow: 0 4px 16px rgba(245, 158, 11, 0.4);
  }
}

.agent-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.agent-name {
  font-size: 18px;
  font-weight: 600;
  color: #1e293b;
}

.agent-status-badge {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.agent-status-badge.status-idle {
  background: #e2e8f0;
  color: #64748b;
}

.agent-status-badge.status-busy {
  background: #fef3c7;
  color: #b45309;
}

.agent-status-badge.status-fault {
  background: #fee2e2;
  color: #b91c1c;
}

.agent-content {
  min-height: 40px;
  margin-bottom: 12px;
}

.current-task {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.task-label {
  font-size: 12px;
  color: #64748b;
  font-weight: 500;
}

.task-name {
  font-size: 14px;
  color: #f59e0b;
  font-weight: 600;
}

.idle-message {
  font-size: 13px;
  color: #94a3b8;
  font-style: italic;
}

.fault-message {
  font-size: 13px;
  color: #ef4444;
  font-weight: 500;
}

.progress-section {
  min-height: 36px;
}

.progress-container {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.progress-label {
  font-size: 12px;
  color: #64748b;
  font-weight: 500;
}

.progress-value {
  font-size: 12px;
  color: #f59e0b;
  font-weight: 600;
}

.progress-bar {
  width: 100%;
  height: 8px;
  background: #e2e8f0;
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #f59e0b, #fbbf24);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.progress-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 36px;
}

.placeholder-idle {
  font-size: 14px;
  color: #cbd5e1;
}

.placeholder-fault {
  font-size: 14px;
  color: #fecaca;
}
</style>
