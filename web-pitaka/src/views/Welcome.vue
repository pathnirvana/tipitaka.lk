<!-- the home page: what this is and where to start (for readers new to the tipitaka) -->
<template>
  <div class="mx-auto max-w-3xl px-4 pb-16 pt-6" :style="{ fontSize: settings.fontPx }" data-testid="welcome">
    <div class="mb-6 flex items-center">
      <img :src="asset('static/images/icon-192.png')" class="mr-4 h-24 w-24 shrink-0" alt="">
      <div>
        <h1 class="text-[1.5em] font-bold text-primary">{{ SITE_NAME }}</h1>
        <p class="text-muted">බුද්ධ ජයන්ති ත්‍රිපිටකයේ පාළි පාඨය, සැමට තේරුම් ගත හැකි සරල සිංහල පරිවර්තනය සමඟ.</p>
      </div>
    </div>

    <h2 class="mb-2 text-[1.15em] text-primary">කියවීම අරඹන්න</h2>
    <div class="-mx-1.5 mb-6 flex flex-wrap" data-testid="start-links">
      <div v-for="s in starts" :key="s.key" class="w-full p-1.5 sm:w-1/2">
        <RouterLink :to="'/' + s.key" class="card block h-full hover:border-primary">
          <div class="font-bold text-primary">{{ s.name }}</div>
          <div class="text-[0.85em] text-muted">{{ s.desc }}</div>
        </RouterLink>
      </div>
    </div>

    <h2 class="mb-2 text-[1.15em] text-primary">භාවිතා කරන ආකාරය</h2>
    <ul class="mb-6 list-disc space-y-1.5 pl-5">
      <li>වම් පස <IconMenu class="inline" /> බොත්තමෙන් සියලු සූත්‍ර ඇති නාමාවලිය විවෘත වේ.</li>
      <li>ඉහළ සෙවුම් කොටුවෙන් සූත්‍ර නාම, සූත්‍ර අන්තර්ගතය සහ පාළි වචන සොයන්න. සිංග්ලිෂ් (singlish) අකුරෙන්ද සෙවිය හැක.</li>
      <li>කියවන ආකාරය තෝරන්න: සිංහල පමණක්, පාළි පමණක්, හෝ පාළිය සමඟ.</li>
      <li>පාළි වචනයක් එබූ විට එහි තේරුම ශබ්දකෝෂයෙන් පෙන්වේ.</li>
      <li>බොහෝ සූත්‍රවලට සජ්ඣායනා (chanting) ඇත.</li>
    </ul>
    <RouterLink to="/help" class="btn">විස්තරාත්මක උපදෙස් / Help</RouterLink>
    <!-- the website only: the stores do not allow an app to point to other ways of getting it (Microsoft Store 10.1.5,
         App Store 2.3.10) -->
    <template v-if="!storeApp">
      <h2 class="mb-2 mt-6 text-[1.15em] text-primary">අන්තර්ජාලය නැතිව</h2>
      <p class="mb-2">අන්තර්ජාලය නැතිව භාවිතා කළ හැකි මෘදුකාංග පහතින් බාගත කරගන්න.</p>
      <div class="-mx-1.5 flex flex-wrap" data-testid="downloads">
        <div v-for="d in downloads" :key="d.name" class="w-full p-1.5 sm:w-1/3">
          <a :href="d.href" target="_blank" rel="noopener" class="card flex h-full items-center hover:border-primary">
            <component :is="d.icon" class="mr-2.5 shrink-0 text-[28px] text-primary" />
            <span class="min-w-0 leading-tight">
              <span class="block text-[0.8em] text-muted">{{ d.from }}</span>
              <span class="block truncate">{{ d.name }}</span>
            </span>
          </a>
        </div>
      </div>
    </template>
    <!-- the discussion forum: another site, so it opens in a new window (in the apps: in the device's browser, as every
         link to another site does). Shown in the apps too: it is not another way of getting the app -->
    <h2 class="mb-2 mt-6 text-[1.15em] text-primary">දහම් සාකච්ඡා</h2>
    <p class="mb-2">ධර්මය පිළිබඳ ප්‍රශ්න ඇසීමට හා සාකච්ඡා කිරීමට දහම් සාකච්ඡා වෙබ් අඩවියට පිවිසෙන්න.</p>
    <div class="-mx-1.5 flex flex-wrap">
      <div class="w-full p-1.5 sm:w-1/2">
        <a :href="FORUM_URL" target="_blank" rel="noopener" data-testid="forum-link" class="card flex h-full items-center hover:border-primary">
          <IconForum class="mr-2.5 shrink-0 text-[28px] text-primary" />
          <span class="min-w-0 leading-tight">
            <span class="block text-[0.8em] text-muted">ask.tipitaka.lk</span>
            <span class="block truncate">දහම් සාකච්ඡා - ප්‍රශ්න හා පිළිතුරු</span>
          </span>
        </a>
      </div>
    </div>
    <p class="mt-6 text-[0.85em] text-muted">
      සරල සිංහල පරිවර්තනය දැනට සූත්‍ර පිටකයේ දීඝ, මජ්ඣිම, සංයුත්ත සහ අඞ්ගුත්තර නිකාය සහ ඛුද්දක නිකායේ බොහෝ ග්‍රන්ථ සඳහා ඇත.
      විනය සහ අභිධර්ම පිටක වල පාළි පාඨය පමණක් ඇත.
    </p>
  </div>
</template>

<script setup lang="ts">
import { useHead } from '@unhead/vue'
import IconMenu from '~icons/mdi/menu'
import IconAndroid from '~icons/mdi/android'
import IconApple from '~icons/mdi/apple'
import IconWindows from '~icons/mdi/microsoft-windows'
import IconForum from '~icons/mdi/forum-outline'
import { isStoreApp } from '@/data/source'
import { useSettings } from '@/stores/settings'
import { SITE_NAME } from '@p/site'

useHead({ title: 'මුල් පිටුව / Home' })
const settings = useSettings()
const asset = (p: string) => import.meta.env.BASE_URL + p
const storeApp = isStoreApp()
const FORUM_URL = 'https://ask.tipitaka.lk/'
const downloads = [
  { name: 'Android', from: 'Google Play', icon: IconAndroid, href: 'https://play.google.com/store/apps/details?id=lk.pitaka.saralatipitaka' },
  { name: 'iPhone / iPad', from: 'App Store', icon: IconApple, href: 'https://apps.apple.com/app/id1434955293' },
  { name: 'Windows', from: 'Microsoft Store', icon: IconWindows, href: 'https://apps.microsoft.com/detail/9N07D9M8373M' },
]
const starts = [
  { key: 'dn', name: 'දීඝ නිකාය', desc: 'දිගු සූත්‍ර 34 - බ්‍රහ්මජාල, සාමඤ්ඤඵල, මහාපරිනිබ්බාන ආදිය' },
  { key: 'mn', name: 'මජ්ඣිම නිකාය', desc: 'මධ්‍යම ප්‍රමාණයේ සූත්‍ර 152' },
  { key: 'sn', name: 'සංයුත්ත නිකාය', desc: 'මාතෘකා අනුව සංග්‍රහ කළ සූත්‍ර' },
  { key: 'an', name: 'අඞ්ගුත්තර නිකාය', desc: 'අංක අනුව සංග්‍රහ කළ සූත්‍ර' },
  { key: 'kn-dhp', name: 'ධම්මපදය', desc: 'ගාථා 423 - ආරම්භ කිරීමට හොඳම තැන' },
  { key: 'kn-khp', name: 'ඛුද්දකපාඨය', desc: 'මංගල, රතන, කරණීය මෙත්ත සූත්‍ර ආදිය' },
]
</script>
