<template>
  <div class="min-h-screen flex">
    <!-- Sidebar -->
    <aside class="w-64 shrink-0 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700 flex flex-col">
      <!-- Logo -->
      <div class="h-16 flex items-center px-6 border-b border-gray-200 dark:border-gray-700">
        <span class="text-xl font-bold text-primary-600">TaskFlow</span>
      </div>

      <!-- Nav -->
      <nav class="flex-1 p-4 overflow-y-auto">
        <slot name="sidebar" />
      </nav>

      <!-- User -->
      <div class="p-4 border-t border-gray-200 dark:border-gray-700">
        <slot name="sidebar-footer" />
      </div>
    </aside>

    <!-- Main -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Topbar -->
      <header class="h-16 shrink-0 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-700 flex items-center px-6 gap-4">
        <slot name="topbar" />
      </header>

      <!-- Content -->
      <main class="flex-1 overflow-auto">
        <slot />
      </main>
    </div>

    <!-- Toast notifications -->
    <ToastContainer />
  </div>
</template>

<script setup>
import ToastContainer from '@/components/ToastContainer.vue'
</script>
