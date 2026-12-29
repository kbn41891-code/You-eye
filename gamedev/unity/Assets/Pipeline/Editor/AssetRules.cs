using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Pipeline.EditorTools
{
    /// <summary>How delivered models are imported. Only touches Assets/Pipeline/Incoming.</summary>
    public class AssetRules : AssetPostprocessor
    {
        public const string Incoming = "Assets/Pipeline/Incoming/";
        public static readonly string[] Loops = { "idle", "walk", "run", "jog", "march", "sneak", "stroll about" };

        bool Ours => assetPath.StartsWith(Incoming);

        void OnPreprocessModel()
        {
            if (!Ours) return;
            var m = (ModelImporter)assetImporter;
            m.useFileScale = true;
            m.importCameras = m.importLights = false;
            m.isReadable = false;
            m.meshCompression = ModelImporterMeshCompression.Low;
            // every person made by the pipeline has the same skeleton, so moves fit each other without converting them
            var person = PipelineBuild.Delivered().Any(a => a.kind == "character" && assetPath == Incoming + a.id + ".fbx");
            m.animationType = person ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            m.importAnimation = person;
            if (person) m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        }

        void OnPreprocessAnimation()
        {
            if (!Ours) return;
            var m = (ModelImporter)assetImporter;
            var clips = m.defaultClipAnimations;
            foreach (var c in clips)
            {
                c.name = c.name.Substring(c.name.LastIndexOf('|') + 1); // Blender writes "Rig|walk"
                c.loopTime = Loops.Contains(c.name);
            }
            m.clipAnimations = clips;
        }
    }
}
