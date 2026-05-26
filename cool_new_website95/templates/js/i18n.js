(function(){
    const run = () => {
        const lang = (navigator.language || 'en').split('-')[0];
        fetch('/locales?l=' + lang)
            .then(r => r.ok ? r.json() : Promise.reject())
            .catch(() => fetch('/locales?l=en').then(r => r.json()))
            .then(t => Object.keys(t).forEach(k => 
                document.querySelectorAll('[i18n="' + k + '"]')
                    .forEach(el => el.textContent = t[k])))
            .catch(e => console.error('Translation failed:', e));
    };
    document.readyState === 'loading' 
        ? document.addEventListener('DOMContentLoaded', run)
        : run();
})();