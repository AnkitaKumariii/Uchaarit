import { useCallback, useEffect, useState } from 'react'
import { ask } from './account'
import type { Report } from './progress'

/** The reports in this person's account, newest first. Visitors have none. */
export function useReports(account: string | undefined) {
  const [reports, setReports] = useState<Report[]>([])
  const [keeping, setKeeping] = useState<Report | null>(null) // A visitor's report, to save once they sign in.
  const [problem, setProblem] = useState('')

  const load = useCallback(async () => {
    try {
      setReports(await (await ask('GET', '/reports')).json())
    } catch (error) {
      console.warn(error)
    }
  }, [])

  useEffect(() => {
    if (!account) return
    let gone = false
    const start = async () => {
      if (keeping) {
        try {
          await ask('POST', '/reports', keeping)
          if (!gone) setProblem('')
        } catch (error) {
          console.warn(error)
          if (!gone) setProblem('Your report could not be saved.')
        }
        if (!gone) setKeeping(null) // This runs the effect again, which loads them.
        return
      }
      await load()
    }
    start()
    return () => {
      gone = true
    }
  }, [account, keeping, load])

  const removeAll = useCallback(async () => {
    try {
      await ask('DELETE', '/reports')
      setReports([])
      setProblem('')
    } catch (error) {
      console.warn(error)
      setProblem('Your reports could not be deleted. Please try again in a minute.')
    }
  }, [])

  return { reports: account ? reports : [], keeping, keep: setKeeping, problem, load, removeAll }
}
