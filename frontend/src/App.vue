<template>
  <RouterView />
</template>

<script setup>
import { onMounted } from 'vue'
import { useUiStore } from '@/stores/ui'

const uiStore = useUiStore()
onMounted(() => uiStore.initTheme())
</script>
