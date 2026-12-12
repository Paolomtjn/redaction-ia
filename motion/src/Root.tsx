import React from 'react';
import {Composition, CalculateMetadataFunction} from 'remotion';
import {MachinalVideo, VideoProps} from './Video';
import defaut from '../props/chatgpt-eau-electricite.json';

const meta: CalculateMetadataFunction<VideoProps> = ({props}) => ({durationInFrames: props.total, fps: 30, width: 1080, height: 1920});

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Machinal" component={MachinalVideo as any} width={1080} height={1920} fps={30} durationInFrames={defaut.total} defaultProps={defaut as any} calculateMetadata={meta as any} />
  </>
);
