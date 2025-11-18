'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import {
  FileText,
  Download,
  Activity,
  Users,
  Upload,
  BarChart3,
  FolderOpen,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle
} from 'lucide-react'
import { ThemeToggle } from '@/components/theme-toggle'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Upload {
  id: string
  filename: string
  protocol_no: string
  project_name: string
  upload_date: string
  total_rows: number
  pass_count: number
  fail_count: number
  pending_count: number
  forms_generated: number
}

interface Form {
  id: string
  sheet_name: string
  validator_name: string
  filename: string
  row_count: number
  generation_date: string
  download_count: number
}

interface Statistics {
  total_uploads: number
  total_forms: number
  this_week: {
    uploads: number
    total_rows: number
    pass_count: number
  }
  top_validators: Array<{
    validator_name: string
    form_count: number
    total_items: number
  }>
}

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState<'overview' | 'uploads' | 'validators'>('overview')
  const [statistics, setStatistics] = useState<Statistics | null>(null)
  const [uploads, setUploads] = useState<Upload[]>([])
  const [selectedUpload, setSelectedUpload] = useState<Upload | null>(null)
  const [uploadForms, setUploadForms] = useState<Form[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchStatistics()
    fetchUploads()
  }, [])

  const fetchStatistics = async () => {
    try {
      const response = await fetch(`${API_URL}/api/statistics`)
      const data = await response.json()
      setStatistics(data)
    } catch (error) {
      console.error('Error fetching statistics:', error)
    }
  }

  const fetchUploads = async () => {
    try {
      setLoading(true)
      const response = await fetch(`${API_URL}/api/admin/uploads?limit=50`)
      const data = await response.json()
      setUploads(data.uploads || [])
    } catch (error) {
      console.error('Error fetching uploads:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchUploadDetails = async (uploadId: string) => {
    try {
      const response = await fetch(`${API_URL}/api/admin/uploads/${uploadId}`)
      const data = await response.json()
      setSelectedUpload(data.upload)
      setUploadForms(data.forms || [])
    } catch (error) {
      console.error('Error fetching upload details:', error)
    }
  }

  const downloadForm = async (formId: string, filename: string) => {
    try {
      const response = await fetch(`${API_URL}/api/admin/forms/${formId}/download`)
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Error downloading form:', error)
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <div className="bg-white dark:bg-gray-800 border-b dark:border-gray-700 shadow-sm">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="bg-[#0073E6] p-2 rounded-lg shadow-md">
                <BarChart3 className="h-8 w-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                  Admin Dashboard
                </h1>
                <p className="text-sm text-gray-600 dark:text-gray-400">AetherClinical - System Management</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <ThemeToggle />
              <Button
                onClick={() => window.location.href = '/'}
                variant="outline"
                className="border-2"
              >
                <Upload className="h-4 w-4 mr-2" />
                Generate New Forms
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container mx-auto py-8 px-4 max-w-7xl">
        {/* Tabs */}
        <div className="flex space-x-2 mb-6">
          <Button
            onClick={() => setActiveTab('overview')}
            className={activeTab === 'overview' ? 'bg-[#0073E6] hover:bg-[#005AB5] text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'}
          >
            <Activity className="h-4 w-4 mr-2" />
            Overview
          </Button>
          <Button
            onClick={() => setActiveTab('uploads')}
            className={activeTab === 'uploads' ? 'bg-[#0073E6] hover:bg-[#005AB5] text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'}
          >
            <FolderOpen className="h-4 w-4 mr-2" />
            Upload History
          </Button>
          <Button
            onClick={() => setActiveTab('validators')}
            className={activeTab === 'validators' ? 'bg-[#0073E6] hover:bg-[#005AB5] text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'}
          >
            <Users className="h-4 w-4 mr-2" />
            Validators
          </Button>
        </div>

        {/* Overview Tab */}
        {activeTab === 'overview' && statistics && (
          <div className="space-y-6">
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-gray-600">Total Uploads</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-blue-600">{statistics.total_uploads}</div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-gray-600">Total Forms</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-purple-600">{statistics.total_forms}</div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-gray-600">This Week</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-green-600">{statistics.this_week.uploads}</div>
                  <div className="text-sm text-gray-600">uploads</div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-gray-600">Pass Items</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-green-600">{statistics.this_week.pass_count}</div>
                  <div className="text-sm text-gray-600">this week</div>
                </CardContent>
              </Card>
            </div>

            {/* Top Validators */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Users className="h-5 w-5 mr-2 text-blue-600" />
                  Top Validators (Last 30 Days)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {statistics.top_validators.map((validator, index) => (
                    <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div className="flex items-center space-x-3">
                        <div className="bg-[#0073E6] text-white w-8 h-8 rounded-full flex items-center justify-center font-bold shadow-md">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{validator.validator_name}</div>
                          <div className="text-sm text-gray-600">{validator.total_items} items validated</div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-2xl font-bold text-blue-600">{validator.form_count}</div>
                        <div className="text-sm text-gray-600">forms</div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Uploads Tab */}
        {activeTab === 'uploads' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Upload List */}
            <Card className="max-h-[800px] overflow-hidden flex flex-col">
              <CardHeader>
                <CardTitle className="flex items-center">
                  <FolderOpen className="h-5 w-5 mr-2 text-blue-600" />
                  Recent Uploads
                </CardTitle>
                <CardDescription>Click an upload to view generated forms</CardDescription>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto">
                <div className="space-y-3">
                  {loading ? (
                    <div className="text-center py-8 text-gray-600">Loading...</div>
                  ) : uploads.length === 0 ? (
                    <div className="text-center py-8 text-gray-600">No uploads found</div>
                  ) : (
                    uploads.map((upload) => (
                      <div
                        key={upload.id}
                        onClick={() => fetchUploadDetails(upload.id)}
                        className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${
                          selectedUpload?.id === upload.id
                            ? 'border-blue-500 bg-blue-50'
                            : 'border-gray-200 hover:border-blue-300'
                        }`}
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex-1">
                            <div className="font-semibold text-gray-900">{upload.filename}</div>
                            <div className="text-sm text-gray-600 mt-1">
                              {upload.protocol_no} • {upload.project_name}
                            </div>
                          </div>
                          <div className="text-2xl font-bold text-blue-600">{upload.forms_generated}</div>
                        </div>
                        <div className="grid grid-cols-3 gap-2 text-xs mt-3">
                          <div className="flex items-center space-x-1">
                            <CheckCircle2 className="h-3 w-3 text-green-600" />
                            <span>{upload.pass_count} Pass</span>
                          </div>
                          <div className="flex items-center space-x-1">
                            <XCircle className="h-3 w-3 text-red-600" />
                            <span>{upload.fail_count} Fail</span>
                          </div>
                          <div className="flex items-center space-x-1">
                            <AlertCircle className="h-3 w-3 text-yellow-600" />
                            <span>{upload.pending_count} Pending</span>
                          </div>
                        </div>
                        <div className="text-xs text-gray-500 mt-2 flex items-center">
                          <Clock className="h-3 w-3 mr-1" />
                          {formatDate(upload.upload_date)}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Forms for Selected Upload */}
            <Card className="max-h-[800px] overflow-hidden flex flex-col">
              <CardHeader>
                <CardTitle className="flex items-center">
                  <FileText className="h-5 w-5 mr-2 text-purple-600" />
                  Generated Forms
                </CardTitle>
                <CardDescription>
                  {selectedUpload
                    ? `Forms for ${selectedUpload.filename}`
                    : 'Select an upload to view forms'}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto">
                {!selectedUpload ? (
                  <div className="text-center py-12 text-gray-500">
                    <FileText className="h-16 w-16 mx-auto mb-4 text-gray-300" />
                    <p>Select an upload to view its generated forms</p>
                  </div>
                ) : uploadForms.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    <p>No forms generated for this upload</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {uploadForms.map((form) => (
                      <div key={form.id} className="p-4 border-2 rounded-lg bg-white">
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <div className="font-semibold text-gray-900 mb-1">{form.filename}</div>
                            <div className="text-sm text-gray-600">
                              {form.sheet_name} • {form.validator_name}
                            </div>
                            <div className="text-sm text-gray-500 mt-2">
                              {form.row_count} items • Downloaded {form.download_count} times
                            </div>
                          </div>
                          <Button
                            onClick={() => downloadForm(form.id, form.filename)}
                            size="sm"
                            className="bg-[#0073E6] hover:bg-[#005AB5] text-white"
                          >
                            <Download className="h-4 w-4 mr-1" />
                            Download
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Validators Tab */}
        {activeTab === 'validators' && statistics && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Users className="h-5 w-5 mr-2 text-blue-600" />
                Validator Workload (Last 30 Days)
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {statistics.top_validators.map((validator, index) => (
                  <div key={index} className="p-4 border rounded-lg">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-semibold text-lg">{validator.validator_name}</div>
                        <div className="text-sm text-gray-600 mt-1">
                          {validator.form_count} forms • {validator.total_items} validation items
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-3xl font-bold text-blue-600">{validator.form_count}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
