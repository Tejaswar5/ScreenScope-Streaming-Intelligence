
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Discover from './pages/Discover'
import ContentCard from './components/ContentCard'

vi.mock('./services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  unwrap: (response) => response.data?.data,
}))

import api from './services/api'

const item = (id, title, extra = {}) => ({
  content_id: id,
  Title: title,
  'Series or Movie': 'Movie',
  'Release Year': 2020,
  Genre: 'Drama, Thriller',
  'IMDb Score': 7.4,
  Country: 'India',
  Runtime: '1-2 hour',
  ...extra,
})

const response = (data) => ({
  data: { data },
})

const filters = {
  types: ['Movie', 'Series'],
  genres: ['Drama', 'Comedy'],
  countries: ['India'],
  years: [2020, 2021],
  added_years: [2021],
  runtimes: ['1-2 hour'],
  view_ratings: ['PG-13'],
}

const results = {
  items: [
    item(1, 'Example Film'),
    item(2, 'Another Film'),
  ],
  total: 2,
  page: 1,
  per_page: 24,
  pages: 1,
}

function setupDiscover(entry = '/discover') {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/discover"
            element={<Discover />}
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  )
}

beforeEach(() => {
  localStorage.clear()

  api.get.mockReset()
  api.post.mockReset()

  api.get.mockImplementation((path, config) => {
    if (path === '/filters') {
      return Promise.resolve(response(filters))
    }

    if (path === '/content' && config?.params?.ids) {
      return Promise.resolve(
        response(
          (config.params.ids || '')
            .split(',')
            .map((id) => item(Number(id), `Compared ${id}`))
        )
      )
    }

    if (path === '/search/semantic') {
      return Promise.resolve(
        response({
          ...results,
          items: [
            item(3, 'Semantic Result', {
              semantic_score: 44.5,
            }),
          ],
          mode: 'tfidf_metadata_relevance',
        })
      )
    }

    if (path === '/content') {
      return Promise.resolve(response(results))
    }

    return Promise.resolve(response({}))
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Discover workflow', () => {
  it('loads catalog results and exposes advanced filters', async () => {
    setupDiscover()

    expect(
      await screen.findByRole('link', { name: 'Example Film' })
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Minimum IMDb rating')
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Netflix added year')
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Runtime')
    ).toBeInTheDocument()
  })

  it('uses the TF-IDF relevance endpoint when relevance search is enabled', async () => {
    setupDiscover('/discover?q=drama')

    await screen.findByRole('link', { name: 'Example Film' })

    fireEvent.click(
      screen.getByLabelText(/Relevance search/)
    )

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith(
        '/search/semantic',
        expect.objectContaining({
          params: expect.objectContaining({
            q: 'drama',
          }),
        })
      )
    })

    expect(
      await screen.findByRole('link', { name: 'Semantic Result' })
    ).toBeInTheDocument()
  })

  it('allows side-by-side comparison of selected titles', async () => {
    setupDiscover()

    await screen.findByRole('link', { name: 'Example Film' })

    fireEvent.click(
      screen.getByRole('button', {
        name: /Add Example Film to comparison/i,
      })
    )

    expect(
      await screen.findByText(/Compare titles/)
    ).toBeInTheDocument()

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith(
        '/content',
        expect.objectContaining({
          params: { ids: '1' },
        })
      )
    })

    expect(
      await screen.findByText('Compared 1')
    ).toBeInTheDocument()
  })
})

describe('ContentCard explanations', () => {
  it('renders evidence-backed recommendation reasons from the API', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <ContentCard
            item={item(11, 'Reasoned title', {
              recommendation_reasons: [
                'Shared genre: Drama',
                'Same director',
              ],
            })}
          />
        </AuthProvider>
      </MemoryRouter>
    )

    expect(
      screen.getByText('Shared genre: Drama')
    ).toBeInTheDocument()

    expect(
      screen.getByText('Same director')
    ).toBeInTheDocument()
  })
})
