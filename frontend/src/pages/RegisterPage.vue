<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-950 px-4">
    <div class="card p-8 w-full max-w-md">
      <!-- Logo -->
      <div class="mb-8 text-center">
        <span class="text-3xl font-bold text-primary-600">TaskFlow</span>
        <p class="mt-2 text-sm text-gray-500">Create your free account</p>
      </div>

      <form @submit.prevent="handleSubmit" novalidate>
        <!-- Full Name -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Full name
          </label>
          <input
            v-model="form.fullName"
            type="text"
            autocomplete="name"
            placeholder="John Doe"
            class="input"
            :class="{ 'border-red-400 focus:ring-red-400': errors.fullName }"
          />
          <p v-if="errors.fullName" class="mt-1 text-xs text-red-500">{{ errors.fullName }}</p>
        </div>

        <!-- Email -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Email
          </label>
          <input
            v-model="form.email"
            type="email"
            autocomplete="email"
            placeholder="you@example.com"
            class="input"
            :class="{ 'border-red-400 focus:ring-red-400': errors.email }"
          />
          <p v-if="errors.email" class="mt-1 text-xs text-red-500">{{ errors.email }}</p>
        </div>

        <!-- Password -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Password
          </label>
          <input
            v-model="form.password"
            type="password"
            autocomplete="new-password"
            placeholder="Min. 8 characters"
            class="input"
            :class="{ 'border-red-400 focus:ring-red-400': errors.password }"
          />
          <p v-if="errors.password" class="mt-1 text-xs text-red-500">{{ errors.password }}</p>
        </div>

        <!-- Confirm Password -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Confirm password
          </label>
          <input
            v-model="form.confirmPassword"
            type="password"
            autocomplete="new-password"
            placeholder="••••••••"
            class="input"
            :class="{ 'border-red-400 focus:ring-red-400': errors.confirmPassword }"
          />
          <p v-if="errors.confirmPassword" class="mt-1 text-xs text-red-500">{{ errors.confirmPassword }}</p>
        </div>

        <!-- Password strength -->
        <div v-if="form.password" class="mb-4 -mt-4">
          <div class="flex gap-1 h-1">
            <div
              v-for="i in 4"
              :key="i"
              class="flex-1 rounded-full transition-colors"
              :class="passwordStrength >= i ? strengthColor : 'bg-gray-200 dark:bg-gray-700'"
            />
          </div>
          <p class="mt-1 text-xs" :class="strengthTextColor">{{ strengthLabel }}</p>
        </div>

        <!-- Server error -->
        <div v-if="serverError" class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600 dark:bg-red-900/20 dark:border-red-800 dark:text-red-400">
          {{ serverError }}
        </div>

        <button type="submit" class="btn-primary w-full" :disabled="loading">
          <span v-if="loading" class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          Create account
        </button>
      </form>

      <p class="mt-6 text-center text-sm text-gray-500">
        Already have an account?
        <RouterLink to="/login" class="text-primary-600 font-medium hover:underline">
          Sign in
        </RouterLink>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const form = reactive({ fullName: '', email: '', password: '', confirmPassword: '' })
const errors = reactive({ fullName: '', email: '', password: '', confirmPassword: '' })
const serverError = ref('')
const loading = ref(false)

// Password strength
const passwordStrength = computed(() => {
  const p = form.password
  if (!p) return 0
  let score = 0
  if (p.length >= 8) score++
  if (/[A-Z]/.test(p)) score++
  if (/[0-9]/.test(p)) score++
  if (/[^A-Za-z0-9]/.test(p)) score++
  return score
})

const strengthLabel = computed(() => {
  return ['', 'Weak', 'Fair', 'Good', 'Strong'][passwordStrength.value]
})

const strengthColor = computed(() => {
  return ['', 'bg-red-400', 'bg-yellow-400', 'bg-blue-400', 'bg-green-400'][passwordStrength.value]
})

const strengthTextColor = computed(() => {
  return ['', 'text-red-500', 'text-yellow-500', 'text-blue-500', 'text-green-500'][passwordStrength.value]
})

function validate() {
  Object.keys(errors).forEach((k) => (errors[k] = ''))
  let valid = true

  if (!form.fullName.trim()) {
    errors.fullName = 'Full name is required'
    valid = false
  }

  if (!form.email) {
    errors.email = 'Email is required'
    valid = false
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    errors.email = 'Enter a valid email address'
    valid = false
  }

  if (!form.password) {
    errors.password = 'Password is required'
    valid = false
  } else if (form.password.length < 8) {
    errors.password = 'Password must be at least 8 characters'
    valid = false
  }

  if (form.password !== form.confirmPassword) {
    errors.confirmPassword = 'Passwords do not match'
    valid = false
  }

  return valid
}

async function handleSubmit() {
  if (!validate()) return

  loading.value = true
  serverError.value = ''

  try {
    await authStore.register(form.email, form.fullName, form.password)
    router.push('/workspaces')
  } catch (err) {
    serverError.value = err.response?.data?.detail || 'Registration failed. Please try again.'
  } finally {
    loading.value = false
  }
}
</script>
