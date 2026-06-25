{\rtf1\ansi\ansicpg1252\cocoartf2822
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fnil\fcharset0 Menlo-Bold;\f1\fnil\fcharset0 Menlo-Regular;\f2\fnil\fcharset0 Menlo-Italic;
}
{\colortbl;\red255\green255\blue255;\red198\green28\blue111;\red2\green32\blue41;\red112\green130\blue132;
\red37\green146\blue134;\red33\green118\blue199;\red71\green91\blue98;\red165\green119\blue5;}
{\*\expandedcolortbl;;\cssrgb\c82745\c21176\c50980;\cssrgb\c0\c16863\c21176;\cssrgb\c51373\c58039\c58824;
\cssrgb\c16471\c63137\c59608;\cssrgb\c14902\c54510\c82353;\cssrgb\c34510\c43137\c45882;\cssrgb\c70980\c53725\c0;}
\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\deftab720
\pard\pardeftab720\partightenfactor0

\f0\b\fs24 \cf2 \cb3 \expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 **Config**
\f1\b0 \cf4 \strokec4  \cf5 \strokec5 `~/litellm/config.yaml`\cf4 \strokec4 :\cb1 \
\pard\pardeftab720\partightenfactor0
\cf4 \cb3 ```yaml\cb1 \
\pard\pardeftab720\partightenfactor0
\cf6 \cb3 \strokec6 model_list\cf4 \strokec4 :\cb1 \
\pard\pardeftab720\partightenfactor0
\cf4 \cb3   - \cf6 \strokec6 model_name\cf4 \strokec4 : \cf5 \strokec5 coder\cf4 \cb1 \strokec4 \
\cb3     \cf6 \strokec6 litellm_params\cf4 \strokec4 :\cb1 \
\cb3       \cf6 \strokec6 model\cf4 \strokec4 : \cf5 \strokec5 openai/qwen3.6-35b-a3b\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_base\cf4 \strokec4 : \cf5 \strokec5 http://localhost:8001/v1\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_key\cf4 \strokec4 : \cf5 \strokec5 sk-none\cf4 \cb1 \strokec4 \
\
\cb3   - \cf6 \strokec6 model_name\cf4 \strokec4 : \cf5 \strokec5 orchestrator\cf4 \cb1 \strokec4 \
\cb3     \cf6 \strokec6 litellm_params\cf4 \strokec4 :\cb1 \
\cb3       \cf6 \strokec6 model\cf4 \strokec4 : \cf5 \strokec5 openai/qwen3.5-4b\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_base\cf4 \strokec4 : \cf5 \strokec5 http://foxservices:8003/v1\cf4 \strokec4      
\f2\i \cf7 \strokec7 # tailnet hostname (orchestrator now on foxservices)
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_key\cf4 \strokec4 : \cf5 \strokec5 sk-none\cf4 \cb1 \strokec4 \
\
\cb3   - \cf6 \strokec6 model_name\cf4 \strokec4 : \cf5 \strokec5 deep-thinker-raw\cf4 \cb1 \strokec4 \
\cb3     \cf6 \strokec6 litellm_params\cf4 \strokec4 :\cb1 \
\cb3       \cf6 \strokec6 model\cf4 \strokec4 : \cf5 \strokec5 openai/qwen3-235b\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_base\cf4 \strokec4 : \cf5 \strokec5 http://deepthink:8004/v1\cf4 \strokec4       
\f2\i \cf7 \strokec7 # tailnet hostname
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 api_key\cf4 \strokec4 : \cf5 \strokec5 sk-none\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 timeout\cf4 \strokec4 : \cf2 \strokec2 3600\cf4 \strokec4                             
\f2\i \cf7 \strokec7 # deep-think can run many minutes
\f1\i0 \cf4 \cb1 \strokec4 \
\
\cb3   
\f2\i \cf7 \strokec7 # Complexity Router \'97 auto-routes by request complexity. Sub-ms, rule-based, zero model calls.
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3   
\f2\i \cf7 \strokec7 # Call model=auto. SIMPLE\uc0\u8594 4B orchestrator, complex\u8594 35B coder, REASONING\u8594 235B (when up).
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3   - \cf6 \strokec6 model_name\cf4 \strokec4 : \cf5 \strokec5 auto\cf4 \cb1 \strokec4 \
\cb3     \cf6 \strokec6 litellm_params\cf4 \strokec4 :\cb1 \
\cb3       \cf6 \strokec6 model\cf4 \strokec4 : \cf5 \strokec5 auto_router/complexity_router\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 complexity_router_config\cf4 \strokec4 :\cb1 \
\cb3         \cf6 \strokec6 tiers\cf4 \strokec4 :\cb1 \
\cb3           \cf6 \strokec6 SIMPLE\cf4 \strokec4 : \cf5 \strokec5 orchestrator\cf4 \cb1 \strokec4 \
\cb3           \cf6 \strokec6 MEDIUM\cf4 \strokec4 : \cf5 \strokec5 coder\cf4 \cb1 \strokec4 \
\cb3           \cf6 \strokec6 COMPLEX\cf4 \strokec4 : \cf5 \strokec5 coder\cf4 \cb1 \strokec4 \
\cb3           \cf6 \strokec6 REASONING\cf4 \strokec4 : \cf5 \strokec5 coder\cf4 \strokec4           
\f2\i \cf7 \strokec7 # \uc0\u8594  deep-thinker-raw once the 235B is online
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3         \cf6 \strokec6 tier_boundaries\cf4 \strokec4 :\cb1 \
\cb3           \cf6 \strokec6 simple_medium\cf4 \strokec4 : \cf2 \strokec2 0.25\cf4 \strokec4        
\f2\i \cf7 \strokec7 # TUNED: 0.15 sent everything to coder, 0.40 sent everything to orchestrator, 0.25 = correct split
\f1\i0 \cf4 \cb1 \strokec4 \
\cb3           \cf6 \strokec6 medium_complex\cf4 \strokec4 : \cf2 \strokec2 0.50\cf4 \cb1 \strokec4 \
\cb3           \cf6 \strokec6 complex_reasoning\cf4 \strokec4 : \cf2 \strokec2 0.75\cf4 \cb1 \strokec4 \
\cb3       \cf6 \strokec6 complexity_router_default_model\cf4 \strokec4 : \cf5 \strokec5 coder\cf4 \strokec4    
\f2\i \cf7 \strokec7 # unmatched/ambiguous \uc0\u8594  capable model, not the 4B
\f1\i0 \cf4 \cb1 \strokec4 \
\
\pard\pardeftab720\partightenfactor0
\cf6 \cb3 \strokec6 litellm_settings\cf4 \strokec4 :\cb1 \
\pard\pardeftab720\partightenfactor0
\cf4 \cb3   \cf6 \strokec6 drop_params\cf4 \strokec4 : \cf8 \strokec8 true\cf4 \cb1 \strokec4 \
\cb3 ```\cb1 \
}