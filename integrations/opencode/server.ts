// OpenCode loads this file as the plugin's server part. Logic lives in ./datamuzzle.ts.
import { Plugin } from '@opencode/plugin'
import { setup, type Ctx } from './datamuzzle.ts'

export default Plugin.define({ id: 'datamuzzle', setup: (ctx) => setup(ctx as unknown as Ctx) })
