import { api, setTokens } from '../api'
import { PaperLeaves } from '../art'
import { Field, Notice, formValues, go, useAction, useAuth } from '../ui'

const Frame = ({ title, children }) => (
  <main className="auth">
    <div className="auth-card">
      <section><h1>{title}</h1>{children}</section>
      <PaperLeaves />
    </div>
  </main>
)

export function Login() {
  const { loadUser } = useAuth()
  const [state, run] = useAction()
  const submit = (e) => {
    const body = formValues(e)
    run(async () => {
      const t = await api('/auth/login/', { method: 'POST', body })
      setTokens(t.access, t.refresh)
      await loadUser()
      if (location.hash === '#/login' || location.hash === '#/register') go('/')
    })
  }
  return (
    <Frame title="ورود">
      <form onSubmit={submit}>
        <Field label="ایمیل" name="email" type="email" required autoComplete="email" dir="ltr" />
        <Field label="رمز عبور" name="password" type="password" required autoComplete="current-password" dir="ltr" />
        <button className="btn wide" disabled={state.busy}>ورود</button>
      </form>
      <Notice {...state} />
      <p className="center"><a href="#/forgot">رمز را فراموش کرده‌اید؟</a> · <a href="#/register">ساخت حساب</a></p>
    </Frame>
  )
}

function Simple({ title, path, fields, extra, button, done }) {
  const [state, run] = useAction()
  const submit = (e) => {
    const body = { ...formValues(e), ...extra }
    run(() => api(path, { method: 'POST', body }), done)
  }
  return (
    <Frame title={title}>
      <form onSubmit={submit}>
        {fields.map((f) => <Field key={f.name} required {...f} />)}
        <button className="btn wide" disabled={state.busy}>{button}</button>
      </form>
      <Notice {...state} />
      <p className="center"><a href="#/login">بازگشت به ورود</a></p>
    </Frame>
  )
}

export const Register = () => (
  <Simple title="ثبت‌نام" path="/auth/register/" button="ساخت حساب"
    done="حساب ساخته شد. ایمیل تأیید ارسال شد؛ اکنون وارد شوید."
    fields={[{ label: 'نام', name: 'first_name' }, { label: 'نام خانوادگی', name: 'last_name' },
      { label: 'ایمیل', name: 'email', type: 'email', dir: 'ltr' },
      { label: 'رمز عبور (حداقل ۸ نویسه)', name: 'password', type: 'password', dir: 'ltr', minLength: 8 }]} />
)

export const Forgot = () => (
  <Simple title="بازیابی رمز" path="/auth/password/reset/" button="ارسال لینک"
    done="اگر این ایمیل ثبت شده باشد، لینک بازیابی ارسال شد."
    fields={[{ label: 'ایمیل', name: 'email', type: 'email', dir: 'ltr' }]} />
)

export const Reset = ({ query }) => (
  <Simple title="رمز جدید" path="/auth/password/confirm/" button="تغییر رمز" done="رمز تغییر کرد."
    extra={{ uid: query.get('uid'), token: query.get('token') }}
    fields={[{ label: 'رمز جدید', name: 'password', type: 'password', dir: 'ltr', minLength: 8 }]} />
)

export const Verify = ({ query }) => (
  <Simple title="تأیید ایمیل" path="/auth/email/verify/" button="تأیید می‌کنم" done="ایمیل تأیید شد."
    extra={{ token: query.get('token') }} fields={[]} />
)
