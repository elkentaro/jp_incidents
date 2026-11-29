/* The image and its caption work without JavaScript. This only translates the page. */
(() => {
  'use strict';
  const english = {};
  document.querySelectorAll('[data-copy]').forEach(node => { english[node.dataset.copy] = node.textContent; });
  english.alt = document.querySelector('[data-copy-alt]').alt;
  const copy = {
    en: english,
    ja: {
      key:'凡例', keyUpstream:'上流', keyDownstream:'下流', keyStandalone:'接続なし', keyBoth:'両方の役割', keyRelated:'その他の関係', keyRelationship:'記録された関係',
      proximity:'接続なしの点には記録された関係がありません。点の位置が近くても、関係があることを意味しません。',
      incidents:'インシデント', sources:'情報源', eyebrow:'インシデントのつながり', title:'インシデント関連マップ', badge:'公開スナップショット',
      intro:'組織名と識別情報を省き、公表済みインシデントのつながりを可視化しています。',
      explanation:'点はインシデントを表します。実線は記録された関係を、点の色は上流・下流・接続のないインシデントを区別します。位置は地理や深刻度を表しません。',
      direct:'起点・単独の事案', directUpstream:'起点となる事案', directStandalone:'単独の事案',
      directExcluded:'件の下流の影響記録を除外しています。上流と下流の両方の役割を持つ事案も除外します。',
      directDefinition:'記録された因果関係に基づく、上流の起点事案と単独事案の合計です。単独事案には上流・下流の因果リンクがありませんが、同一組織の別事案など、その他の関係が記録されている場合があります。',
      total:'収録インシデント', linked:'関係が記録されたインシデント', links:'記録された関係', networks:'つながったネットワーク',
      rankingTitle:'上流インシデント 上位3件', rankingIntro:'下流インシデントの総数順。組織や事案の識別情報は匿名化しています。',
      anonymousUpstream:'匿名の上流インシデント', downstreamTotal:'下流インシデント数', downstreamShare:'下流全体の割合',
      rankingBase:'このスナップショットの下流インシデント総数：',
      rankingDefinition:'直接・間接につながる下流インシデントを、上流インシデントごとに重複なく数えています。割合の分母は、上流が不明または国外の事案を含む、このスナップショットの下流インシデント全体です。複数の上流に共通する下流事案は、それぞれの順位に含まれる場合があります。',
      rankingMethod:'集計方法', rankingIdentity:'順位はこのスナップショット内の位置であり、固定の識別子ではありません。',
      rankingRefresh:'公開のたびに更新します。',
      rankingEmpty:'このスナップショットには、下流とのつながりが記録された上流インシデントはありません。',
      updated:'最終更新', open:'高解像度の画像を開く ↗',
      alt:'匿名化したインシデントの関連図。オレンジの上流ノードから青い下流ノードにつながり、紫のインシデントは同じマップ内に接続線なしで表示されています。',
      readingTitle:'マップの見方', reading:'オレンジは上流、青は下流、紫は関係が記録されていないインシデントを示します。青緑は上流と下流の両方の役割、濃い灰色はその他の関係を示します。線がないことは、無関係である証明ではありません。',
      snapshotTitle:'この画像について', snapshot:'公開済みのインシデントや関係が変わるたびに静止画像を更新し、通常の公開処理では少なくとも24時間ごとに更新します。大きな上流クラスターの周囲には余白を設け、被害組織の点が重ならないようにしています。組織名、インシデントID、出典リンク、発生日は省略し、接続パターンを保持しています。記録された関係の概観であり、日本のサイバーインシデントを網羅するものではありません。',
      sourceUpdated:'元データ更新', browse:'インシデント一覧を見る', footer:'公開情報に基づく、記録された関係の匿名化マップ。', back:'インシデント一覧へ'
    },
    es: {
      key:'Leyenda', keyUpstream:'Origen', keyDownstream:'Afectado', keyStandalone:'Sin conexiones', keyBoth:'Ambos roles', keyRelated:'Otras relaciones', keyRelationship:'Relación registrada',
      proximity:'Los nodos sin conexiones no tienen relaciones registradas; la proximidad no implica una relación.',
      incidents:'Incidentes', sources:'Fuentes', eyebrow:'LAS CONEXIONES ENTRE INCIDENTES', title:'Mapa de relaciones', badge:'Instantánea publicada',
      intro:'Una vista de las conexiones entre incidentes públicos, sin nombres de organizaciones ni identificadores.',
      explanation:'Cada punto representa un incidente. Las líneas continuas muestran relaciones registradas; los colores distinguen incidentes de origen, afectados y sin conexiones. La posición no representa geografía ni gravedad.',
      direct:'Incidentes directos', directUpstream:'Incidentes de origen', directStandalone:'Incidentes independientes',
      directExcluded:'registros afectados por otros incidentes excluidos, incluidos los que tienen ambos roles.',
      directDefinition:'Incidentes directos = de origen + independientes, según las relaciones causales registradas. Los independientes no tienen vínculos causales con incidentes de origen o afectados, pero pueden tener otras relaciones, como sucesos distintos en la misma organización.',
      total:'Incidentes en la imagen', linked:'Con conexiones registradas', links:'Conexiones registradas', networks:'Redes conectadas', updated:'Última actualización', open:'Abrir imagen en alta resolución ↗',
      rankingTitle:'Los 3 principales incidentes de origen', rankingIntro:'Ordenados por el total de incidentes afectados. Las identidades están anonimizadas.',
      anonymousUpstream:'Incidente de origen anónimo', downstreamTotal:'Incidentes afectados', downstreamShare:'Porcentaje de afectados',
      rankingBase:'Total de incidentes afectados en esta instantánea:',
      rankingDefinition:'Se incluyen incidentes afectados directa e indirectamente, contados una vez por incidente de origen. Los porcentajes usan todos los incidentes afectados de esta instantánea, incluidos los de origen desconocido o extranjero. Un incidente afectado compartido puede figurar en más de una posición.',
      rankingMethod:'Cómo se calculan los totales', rankingIdentity:'Las posiciones corresponden a esta instantánea; no son identificadores permanentes.',
      rankingRefresh:'Se actualizan con cada publicación.',
      rankingEmpty:'No hay incidentes de origen con conexiones a incidentes afectados en esta instantánea.',
      alt:'Mapa anonimizado. Los nodos naranjas de origen conectan con nodos azules afectados; los incidentes morados aparecen en el mismo mapa sin líneas de conexión.',
      readingTitle:'Cómo leer el mapa', reading:'Naranja: origen; azul: afectado; morado: sin conexiones registradas. Verde azulado: ambos roles; gris oscuro: otras relaciones. La ausencia de una línea no demuestra que dos incidentes no estén relacionados.',
      snapshotTitle:'Acerca de esta imagen', snapshot:'La imagen se actualiza cuando cambian los incidentes o las relaciones publicadas y, durante la publicación normal, al menos cada 24 horas. Los grupos grandes de origen tienen más espacio alrededor de sus incidentes afectados. Se omiten nombres, identificadores, enlaces y fechas de incidentes, conservando las conexiones. Muestra relaciones registradas, no todos los incidentes de Japón.',
      sourceUpdated:'Datos de origen actualizados', browse:'Ver el índice de incidentes', footer:'Informes públicos. Relaciones registradas. Una vista anonimizada.', back:'Volver a los incidentes'
    }
  };
  function apply(language) {
    if (!copy[language]) language = 'en';
    document.documentElement.lang = language;
    document.title = copy[language].title + ' — JP Incident Monitor';
    document.querySelectorAll('[data-copy]').forEach(node => { node.textContent = copy[language][node.dataset.copy]; });
    document.querySelector('[data-copy-alt]').alt = copy[language].alt;
    const dates = new Intl.DateTimeFormat(language === 'ja' ? 'ja-JP' : language === 'es' ? 'es' : 'en-GB', {
      timeZone:'UTC', dateStyle:'medium', timeStyle:'short'
    });
    document.querySelectorAll('time[datetime]').forEach(node => {
      node.textContent = dates.format(new Date(node.dateTime)) + ' UTC';
    });
    document.querySelectorAll('[data-lang]').forEach(button => {
      const active = button.dataset.lang === language;
      button.classList.toggle('is-active', active); button.setAttribute('aria-pressed', String(active));
    });
    try { localStorage.setItem('jp-incidents-language', language); } catch (_) {}
  }
  document.querySelectorAll('[data-lang]').forEach(button => button.addEventListener('click', () => apply(button.dataset.lang)));
  let language = 'en';
  try { language = localStorage.getItem('jp-incidents-language') || 'en'; } catch (_) {}
  apply(language);
})();
